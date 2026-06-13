import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Callable, Any
from PIL import Image


def resize_to_1080p(image_path: str) -> None:
    """
    Resizes the image at image_path to exactly 1920x1080 (1080p 16:9).
    Since Imagen 3 outputs 16:9 images, scaling them to 1920x1080 keeps
    them perfectly flush without distorting the aspect ratio.
    """
    try:
        with Image.open(image_path) as img:
            if img.size != (1920, 1080):
                # Using Resampling.LANCZOS for high quality resizing
                resized_img = img.resize((1920, 1080), Image.Resampling.LANCZOS)
                # Overwrite original image with the 1080p version
                resized_img.save(image_path, "JPEG", quality=95)
    except Exception as e:
        raise RuntimeError(f"Failed to resize image to 1080p: {str(e)}")


def convert_single_track(
    ffmpeg_path: str, audio_path: str, image_path: str, output_path: str
) -> Dict[str, Any]:
    """
    Converts a single audio track and image to an MP4 video using FFmpeg.
    Ensures the audio stream is copied directly (-c:a copy) for lossless quality.
    """
    # 1. Resize image to exactly 1080p to make sure output video is standard 1080p
    try:
        resize_to_1080p(image_path)
    except Exception as e:
        return {
            "audio": audio_path,
            "success": False,
            "error": f"Image resizing failed: {str(e)}",
        }

    # 2. Build FFmpeg command
    # -loop 1: loops the input image
    # -framerate 1: 1 frame per second (highly efficient for static images)
    # -c:v libx264 -tune stillimage: standard and highly compatible H.264 still-image encoding
    # -c:a copy: copy the MP3 stream directly without any re-encoding (lossless)
    # -shortest: end the video as soon as the audio ends
    # -pix_fmt yuv420p: standard pixel format for YouTube compatibility
    cmd = [
        ffmpeg_path,
        "-y",
        "-loop",
        "1",
        "-framerate",
        "1",
        "-i",
        image_path,
        "-i",
        audio_path,
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-c:a",
        "copy",
        "-shortest",
        "-pix_fmt",
        "yuv420p",
        output_path,
    ]

    try:
        # Run ffmpeg subprocess, redirecting output
        subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
        )
        return {"audio": audio_path, "success": True, "output": output_path}
    except subprocess.CalledProcessError as e:
        error_msg = e.stderr or e.stdout or "Unknown FFmpeg error"
        return {
            "audio": audio_path,
            "success": False,
            "error": f"FFmpeg error: {error_msg.strip()}",
        }
    except Exception as e:
        return {
            "audio": audio_path,
            "success": False,
            "error": f"Failed to execute FFmpeg: {str(e)}",
        }


def convert_tracks_in_parallel(
    ffmpeg_path: str,
    tasks: List[Dict[str, str]],
    max_workers: int = 4,
    callback: Callable[[Dict[str, Any]], None] = None,
) -> List[Dict[str, Any]]:
    """
    Executes multiple conversion tasks in parallel.

    Args:
        ffmpeg_path: Path to the ffmpeg executable.
        tasks: A list of dicts, each with keys 'audio_path', 'image_path', and 'output_path'.
        max_workers: Maximum number of concurrent FFmpeg processes.
        callback: Optional callback triggered when a single task completes.

    Returns:
        A list of result dicts containing status and details of each conversion.
    """
    results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks to the pool
        futures_map = {
            executor.submit(
                convert_single_track,
                ffmpeg_path,
                task["audio_path"],
                task["image_path"],
                task["output_path"],
            ): task
            for task in tasks
        }

        # Collect results as they complete
        for future in as_completed(futures_map):
            task_info = futures_map[future]
            try:
                res = future.result()
                results.append(res)
                if callback:
                    callback(res)
            except Exception as e:
                failed_res = {
                    "audio": task_info["audio_path"],
                    "success": False,
                    "error": f"Thread execution error: {str(e)}",
                }
                results.append(failed_res)
                if callback:
                    callback(failed_res)

    return results
