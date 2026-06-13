import os
import sys
import click
from dotenv import load_dotenv

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
    TimeRemainingColumn,
)

from music_to_video.utils import find_ffmpeg, clean_filename_to_prompt
from music_to_video.image_gen import ImageGenerator
from music_to_video.converter import convert_tracks_in_parallel

# Load environment variables from .env file
load_dotenv()

console = Console()


@click.command()
@click.option(
    "--input-dir",
    "-i",
    required=True,
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
    help="Path to the directory containing MP3 files.",
)
@click.option(
    "--output-dir",
    "-o",
    required=True,
    type=click.Path(file_okay=False, dir_okay=True, writable=True),
    help="Path to the directory where output MP4 videos will be saved.",
)
@click.option(
    "--ffmpeg-path",
    type=click.Path(exists=True, file_okay=True, dir_okay=False),
    help="Direct path to the ffmpeg executable.",
)
@click.option("--api-key", help="API key for the selected image generation provider.")
@click.option(
    "--provider",
    default="auto",
    show_default=True,
    type=click.Choice(["auto", "gemini", "openai", "stability"], case_sensitive=False),
    help='AI image generation provider. "auto" detects key from environment.',
)
@click.option(
    "--parallel-jobs",
    "-j",
    default=4,
    show_default=True,
    type=click.IntRange(1, 16),
    help="Number of parallel FFmpeg conversion tasks to run.",
)
@click.option(
    "--style-prefix",
    default=None,
    help="Custom prompt prefix to style the generated images.",
)
@click.option(
    "--style-suffix",
    default=None,
    help="Custom prompt suffix to style the generated images.",
)
@click.option(
    "--skip-existing",
    is_flag=True,
    default=True,
    show_default=True,
    help="Skip image generation and conversion if the output MP4 already exists.",
)
@click.option(
    "--keep-images",
    is_flag=True,
    default=True,
    show_default=True,
    help="Keep the generated JPEG cover images in a subdirectory.",
)
def cli(
    input_dir: str,
    output_dir: str,
    ffmpeg_path: str,
    api_key: str,
    provider: str,
    parallel_jobs: int,
    style_prefix: str,
    style_suffix: str,
    skip_existing: bool,
    keep_images: bool,
):
    """
    Bulk MP3 to MP4 video converter using Gemini Imagen 3 and FFmpeg.
    Converts a directory of audio files into YouTube-ready widescreen videos.
    """
    console.print(
        Panel.fit(
            "[bold cyan]Music to Video (MP4) Bulk Converter[/bold cyan]\n"
            "[dim]Powered by Gemini Imagen 3 and FFmpeg[/dim]",
            border_style="cyan",
        )
    )

    # 1. Resolve FFmpeg
    ffmpeg_exe = find_ffmpeg(ffmpeg_path)
    if not ffmpeg_exe:
        console.print(
            "[bold red]Error:[/bold red] FFmpeg executable not found. "
            "Please install FFmpeg or specify its path using [bold]--ffmpeg-path[/bold] "
            "or set [bold]FFMPEG_PATH[/bold] in your [bold].env[/bold] file.\n"
            "Download FFmpeg: https://ffmpeg.org/download.html",
            style="red",
        )
        sys.exit(1)

    console.print(f"[green][OK][/green] Found FFmpeg: [cyan]{ffmpeg_exe}[/cyan]")

    # 2. Setup Directories
    input_path = os.path.abspath(input_dir)
    output_path = os.path.abspath(output_dir)

    os.makedirs(output_path, exist_ok=True)

    # Directory to store the generated cover images
    images_subdir = os.path.join(output_path, "generated_images")
    os.makedirs(images_subdir, exist_ok=True)

    # 3. Scan for MP3s
    audio_files = [f for f in os.listdir(input_path) if f.lower().endswith(".mp3")]

    if not audio_files:
        console.print(
            f"[bold yellow]Warning:[/bold yellow] No MP3 files found in '{input_path}'.",
            style="yellow",
        )
        sys.exit(0)

    console.print(
        f"[green][OK][/green] Found [cyan]{len(audio_files)}[/cyan] MP3 files in input directory."
    )

    # 4. Initialize Image Generator
    try:
        generator = ImageGenerator(provider=provider, api_key=api_key)
    except ValueError as e:
        console.print(
            f"[bold red]Error:[/bold red] {e}\n"
            "Please configure the appropriate API key (GEMINI_API_KEY, OPENAI_API_KEY, or STABILITY_API_KEY) "
            "in your [bold].env[/bold] file or pass it via [bold]--api-key[/bold].",
            style="red",
        )
        sys.exit(1)

    # 5. Process Tracks: Image Generation (Sequential)
    tasks_to_convert = []
    skipped_count = 0

    console.print(
        "\n[bold]Step 1: Generating High Quality Widescreen Cover Images...[/bold]"
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
        console=console,
    ) as progress:
        img_task_id = progress.add_task("Processing tracks...", total=len(audio_files))

        for audio_file in audio_files:
            audio_full_path = os.path.join(input_path, audio_file)
            base_name, _ = os.path.splitext(audio_file)

            output_video_path = os.path.join(output_path, f"{base_name}.mp4")
            cover_image_path = os.path.join(images_subdir, f"{base_name}.jpg")

            # Check if output video already exists and if we should skip
            if skip_existing and os.path.exists(output_video_path):
                progress.update(
                    img_task_id,
                    advance=1,
                    description=f"Skipping (Exists): {audio_file}",
                )
                skipped_count += 1
                continue

            # Update progress description
            progress.update(img_task_id, description=f"Image for: {audio_file}")

            # Clean filename to prompt keyword
            cleaned_track_name = clean_filename_to_prompt(audio_file)

            # Generate image if it doesn't exist yet (acts as cache)
            if not os.path.exists(cover_image_path):
                try:
                    generator.generate(
                        track_name=cleaned_track_name,
                        output_path=cover_image_path,
                        style_prefix=style_prefix,
                        style_suffix=style_suffix,
                    )
                except Exception as e:
                    console.print(
                        f"\n[red][ERROR][/red] Image generation failed for '{audio_file}': {e}",
                        style="red",
                    )
                    # Move to next track but don't add to conversion queue
                    progress.update(img_task_id, advance=1)
                    continue

            # Add to conversion queue
            tasks_to_convert.append(
                {
                    "audio_path": audio_full_path,
                    "image_path": cover_image_path,
                    "output_path": output_video_path,
                }
            )
            progress.update(img_task_id, advance=1)

    if skipped_count > 0:
        console.print(
            f"[yellow][INFO][/yellow] Skipped [cyan]{skipped_count}[/cyan] tracks because their output videos already exist."
        )

    if not tasks_to_convert:
        console.print(
            "[green][OK] All videos are already up to date. Nothing to convert.[/green]"
        )
        # Optionally clean up images directory if empty and requested not to keep
        if not keep_images and not os.listdir(images_subdir):
            os.rmdir(images_subdir)
        sys.exit(0)

    # 6. Process Tracks: FFmpeg Transcoding (Parallel)
    console.print(
        f"\n[bold]Step 2: Encoding Videos in Parallel ({parallel_jobs} workers)...[/bold]"
    )

    conversion_results = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
        console=console,
    ) as progress:
        conv_task_id = progress.add_task(
            "Converting to MP4...", total=len(tasks_to_convert)
        )

        def on_task_complete(result):
            audio_name = os.path.basename(result["audio"])
            if result["success"]:
                progress.update(
                    conv_task_id, advance=1, description=f"Finished: {audio_name}"
                )
            else:
                progress.update(
                    conv_task_id, advance=1, description=f"Failed: {audio_name}"
                )
            conversion_results.append(result)

        # Run conversion in thread pool
        convert_tracks_in_parallel(
            ffmpeg_path=ffmpeg_exe,
            tasks=tasks_to_convert,
            max_workers=parallel_jobs,
            callback=on_task_complete,
        )

    # 7. Print Summary Report
    console.print("\n[bold cyan]=== Processing Summary ===[/bold cyan]\n")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Track Name", style="dim")
    table.add_column("Status", justify="center")
    table.add_column("Details")

    success_count = 0
    failure_count = 0

    # Report skipped items
    for audio_file in audio_files:
        base_name, _ = os.path.splitext(audio_file)
        out_video = os.path.join(output_path, f"{base_name}.mp4")

        # Check if it was skipped
        if (
            skip_existing
            and os.path.exists(out_video)
            and not any(
                r["audio"] == os.path.join(input_path, audio_file)
                for r in conversion_results
            )
        ):
            table.add_row(
                audio_file, "[yellow]SKIPPED[/yellow]", "Output video already exists"
            )
            success_count += 1
            continue

        # Check conversion result
        res = next(
            (
                r
                for r in conversion_results
                if r["audio"] == os.path.join(input_path, audio_file)
            ),
            None,
        )
        if res:
            if res["success"]:
                table.add_row(
                    audio_file,
                    "[green]SUCCESS[/green]",
                    f"Saved to {os.path.basename(res['output'])}",
                )
                success_count += 1
            else:
                table.add_row(audio_file, "[red]FAILED[/red]", res["error"])
                failure_count += 1
        else:
            table.add_row(
                audio_file,
                "[red]FAILED[/red]",
                "Image generation failed or skipped during processing",
            )
            failure_count += 1

    console.print(table)

    # Post-clean Cover Images if not keep_images
    if not keep_images:
        console.print("[dim]Cleaning up generated JPEG images as requested...[/dim]")
        for task in tasks_to_convert:
            if os.path.exists(task["image_path"]):
                try:
                    os.remove(task["image_path"])
                except OSError:
                    pass
        # Remove the directory itself if it is empty
        try:
            if not os.listdir(images_subdir):
                os.rmdir(images_subdir)
        except OSError:
            pass

    console.print(
        f"\n[bold green]Done![/bold green] Success: {success_count}, Failed: {failure_count}"
    )


if __name__ == "__main__":
    cli()
