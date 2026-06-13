# Music to Video (MP4) Bulk Converter

A lightweight, efficient command-line tool in Python to bulk-convert a folder of MP3 audio files into YouTube-ready widescreen MP4 video files. 

It automatically generates high-quality widescreen cover art using Gemini's **Imagen 4.0** API based on the audio filenames and copies the audio stream directly without any lossy re-encoding, preserving 100% of the original audio quality.

---

## Features

- **Gemini Imagen 4.0 Integration**: Automatically generates custom, widescreen (`16:9`) cover artwork.
- **1080p Widescreen Resolution**: Automatically resizes all generated images to exactly `1920x1080` (1080p widescreen) using high-quality downsampling before encoding.
- **Lossless Audio Copying**: Uses FFmpeg stream copying (`-c:a copy`) to multiplex the original audio stream into the MP4 container without re-encoding, resulting in zero quality loss and near-instant processing.
- **Parallel Processing**: Encodes multiple videos concurrently to speed up bulk conversions.
- **Caching & Resuming**: Automatically skips generating images or encoding videos if the outputs already exist.
- **Cross-Platform**: Tested and fully compatible with Windows, macOS, and Linux.

---

## Prerequisites

### 1. Python 3.9+
Make sure Python is installed.

### 2. FFmpeg Installation
This tool requires FFmpeg to be installed on your system. 

#### **Windows**
If not already installed, download the static builds from [ffmpeg.org](https://ffmpeg.org/download.html).
*Alternatively*, if you have **DownloadHelper CoApp**, **Chocolatey**, or **Scoop** installed, the tool will automatically discover the executable.
*To manually add to PATH:* Download, extract, and add the `bin` folder containing `ffmpeg.exe` to your system Environment Variables.

#### **macOS**
Install via Homebrew:
```bash
brew install ffmpeg
```
The tool will automatically detect Homebrew's default path at `/opt/homebrew/bin/ffmpeg` or `/usr/local/bin/ffmpeg`.

#### **Linux**
Install via your package manager:
```bash
# Debian/Ubuntu
sudo apt update && sudo apt install ffmpeg

# Fedora/CentOS
sudo dnf install ffmpeg
```

---

## Installation & Setup

1. **Clone or download** this repository.
2. Initialize virtual environment and install packages using `uv` (recommended) or `pip`:
   ```bash
   # Using uv
   uv venv
   .venv\Scripts\activate   # On Windows
   source .venv/bin/activate # On macOS/Linux
   uv pip install -e .
   ```
3. Copy `.env.example` to `.env` and fill in your **Gemini API Key**:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key_here
   ```

---

## Usage

Run the converter by pointing it to your MP3 folder and specifying a destination output folder:

```bash
music-to-video --input-dir "path/to/mp3s" --output-dir "path/to/output"
```

### CLI Options

| Option | Shortcut | Description | Default |
|---|---|---|---|
| `--input-dir` | `-i` | Path to the directory containing MP3 files. (Required) | |
| `--output-dir` | `-o` | Destination directory to save output MP4 videos. (Required) | |
| `--parallel-jobs` | `-j` | Number of concurrent FFmpeg processes to run. | `4` |
| `--style-prefix` | | Custom prefix to style the generated artwork prompts. | |
| `--style-suffix` | | Custom suffix to style the generated artwork prompts. | |
| `--api-key` | | Overrides the `GEMINI_API_KEY` from `.env`. | |
| `--ffmpeg-path` | | Direct path to your `ffmpeg` binary (if not auto-discovered). | |
| `--keep-images` | | Retain the generated JPEG cover images in a subdirectory. | `True` |
| `--skip-existing`| | Skip tracks if their output MP4 files already exist. | `True` |

---

## Running Tests

To run the unit tests and check test coverage:

1. Install testing dependencies:
   ```bash
   uv pip install pytest pytest-cov
   ```
2. Execute pytest:
   ```bash
   pytest
   ```
3. To view test coverage report:
   ```bash
   pytest --cov=music_to_video
   ```
