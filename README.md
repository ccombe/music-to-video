# Music to Video (MP4) Bulk Converter

A fast, standalone command-line tool written in [Blood](https://github.com/anomalyco/blood) that bulk-converts a folder of MP3 audio files into YouTube-ready 1080p widescreen MP4 video files.

It automatically generates `16:9` cover artwork via **Gemini Imagen 4.0**, **OpenAI DALL-E 3**, or **Stability AI SD3**, resizes images to `1920x1080` in pure Blood (`image` package), and muxes the original audio stream directly with FFmpeg (`-c:a copy`) for lossless audio quality.

---

## Features

- **Native Blood binary**: Compiles to a single standalone executable with zero Python runtime or Pillow dependency.
- **Multi-Provider AI Cover Art**: Supports Gemini Imagen 4.0 (`GEMINI_API_KEY`), OpenAI DALL-E 3 (`OPENAI_API_KEY`), and Stability AI SD3 (`STABILITY_API_KEY`) with automatic provider detection and retry/backoff on HTTP 429.
- **1080p Widescreen Resolution**: Resizes generated cover images to exactly `1920x1080` using Blood's pure `image` package before encoding.
- **Audited TLS/HTTPS**: Uses Blood's `http` client backed by `crypto.awslc` and `tls.awslc` (AWS-LC).
- **Lossless Audio Copying**: Uses FFmpeg stream copying (`-c:a copy`) with `libx264 -tune stillimage -pix_fmt yuv420p` for YouTube compatibility.
- **Parallel Processing**: Encodes multiple tracks concurrently using Blood structured concurrency (`std.tasks.for_n_bounded` with `PoolTasks`).
- **Caching & Resuming**: Automatically skips generating images or encoding videos when outputs already exist.
- **Dotenv Support**: Loads configuration from `.env` via Blood's `config.dotenv` package.

---

## Prerequisites

### 1. Blood Toolchain (`0.0.30+`)
Install Blood from [anomalyco/blood](https://github.com/anomalyco/blood):
```bash
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/HEAD/tools/install/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```
Native builds also require **Clang 16+** (used to compile Blood output and AWS-LC TLS sources).

### 2. FFmpeg
Install FFmpeg and ensure it is on `PATH` (or pass `--ffmpeg-path` / set `FFMPEG_PATH` in `.env`).

- **Linux (Debian/Ubuntu):** `sudo apt update && sudo apt install ffmpeg`
- **Linux (Fedora/CentOS):** `sudo dnf install ffmpeg`
- **macOS (Homebrew):** `brew install ffmpeg`
- **Windows:** Download from [ffmpeg.org](https://ffmpeg.org/download.html) (Chocolatey, Scoop, and DownloadHelper CoApp default paths are also auto-discovered).

---

## Setup & Build

1. Copy `.env.example` to `.env` and set at least one provider API key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   # OPENAI_API_KEY=your_openai_api_key_here
   # STABILITY_API_KEY=your_stability_api_key_here
   # FFMPEG_PATH=
   ```
2. Build the native binary:
   ```bash
   blood build -o dist/music-to-video
   ```

---

## Usage

```bash
./dist/music-to-video --input-dir "path/to/mp3s" --output-dir "path/to/output"
```

Or run directly with Blood:

```bash
blood run -- --input-dir "path/to/mp3s" --output-dir "path/to/output"
```

### CLI Options

| Option | Shortcut | Description | Default |
|---|---|---|---|
| `--input-dir <DIR>` | `-i` | Path to the directory containing MP3 files. (Required) | |
| `--output-dir <DIR>` | `-o` | Destination directory to save output MP4 videos. (Required) | |
| `--ffmpeg-path <PATH>` | | Direct path to the `ffmpeg` executable. | auto |
| `--api-key <KEY>` | | Overrides the API key from environment / `.env`. | |
| `--provider <NAME>` | | Image provider: `auto`, `gemini`, `openai`, `stability`. | `auto` |
| `--parallel-jobs <1-16>` | `-j` | Number of concurrent FFmpeg processes to run. | `4` |
| `--style-prefix <TEXT>` | | Custom prefix to style generated artwork prompts. | |
| `--style-suffix <TEXT>` | | Custom suffix to style generated artwork prompts. | |
| `--skip-existing` / `--no-skip-existing` | | Skip tracks if their output MP4 files already exist. | `true` |
| `--keep-images` / `--no-keep-images` | | Retain generated JPEG cover images in `generated_images/`. | `true` |
| `--version` | `-V` | Print version and exit. | |
| `--help` | `-h` | Print help and exit. | |

---

## Project Layout

```text
package.blood            # Blood package manifest and capability grants
package.lock             # Locked Blood dependencies (http, image, config, crypto.awslc, tls.awslc)
src/
  types.blood            # Domain types, errors, and constants
  utils.blood            # FFmpeg discovery, recursive filename-to-prompt cleaning, dotenv loading
  utils_tests.blood      # Unit tests for utils
  image_gen.blood        # Gemini Imagen 4.0, OpenAI DALL-E 3, and Stability SD3 HTTP clients
  image_gen_tests.blood  # Unit tests with http.Client.Stub and Clock.Test
  converter.blood        # Pure-Blood 1080p JPEG resizing and parallel FFmpeg runner
  converter_tests.blood  # Unit tests including real 1920x1080 JPEG resize round-trips
  cli.blood              # Flag parser, orchestration pipeline, and summary table
  cli_tests.blood        # End-to-end CLI tests using MemFs, stub HTTP, and mock services
  main.blood             # Entry point providing Host, PoolTasks, AWS-LC TLS, and live services
```

---

## Development & Verification

```bash
blood check --all-errors
blood lint
blood test
blood build -o dist/music-to-video
```
