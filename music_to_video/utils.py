import os
import re
import shutil
import sys


def find_ffmpeg(custom_path: str = None) -> str:
    """
    Attempts to locate the ffmpeg executable.
    1. Checks custom_path if provided.
    2. Checks FFMPEG_PATH environment variable.
    3. Checks system PATH using shutil.which.
    4. Scans standard installation folders depending on the OS.

    Returns the path to the executable if found, or None.
    """
    # 1. Custom path
    if custom_path:
        resolved = shutil.which(custom_path) or (
            custom_path if os.path.exists(custom_path) else None
        )
        if resolved:
            return os.path.abspath(resolved)

    # 2. Env variable
    env_path = os.environ.get("FFMPEG_PATH")
    if env_path:
        resolved = shutil.which(env_path) or (
            env_path if os.path.exists(env_path) else None
        )
        if resolved:
            return os.path.abspath(resolved)

    # 3. System PATH
    resolved = shutil.which("ffmpeg")
    if resolved:
        return os.path.abspath(resolved)

    # 4. OS-specific standard directories
    system = sys.platform.lower()

    if system.startswith("win"):
        # Common Windows paths
        win_paths = [
            r"C:\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files (x86)\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files\DownloadHelper CoApp\ffmpeg.exe",
        ]
        # Look in local app data (e.g. scoop, chocolatey, winget)
        local_appdata = os.environ.get("LOCALAPPDATA")
        if local_appdata:
            win_paths.append(
                os.path.join(local_appdata, "Programs", "ffmpeg", "bin", "ffmpeg.exe")
            )
            win_paths.append(
                os.path.join(
                    local_appdata,
                    "scoop",
                    "apps",
                    "ffmpeg",
                    "current",
                    "bin",
                    "ffmpeg.exe",
                )
            )

        for path in win_paths:
            if os.path.exists(path):
                return os.path.abspath(path)

    elif system.startswith("darwin"):
        # macOS Homebrew / MacPorts paths
        mac_paths = [
            "/opt/homebrew/bin/ffmpeg",
            "/usr/local/bin/ffmpeg",
            "/opt/local/bin/ffmpeg",
        ]
        for path in mac_paths:
            if os.path.exists(path):
                return path

    elif system.startswith("linux"):
        # Common Linux paths (though usually in PATH)
        linux_paths = [
            "/usr/bin/ffmpeg",
            "/usr/local/bin/ffmpeg",
            "/usr/bin/snap/bin/ffmpeg",
        ]
        for path in linux_paths:
            if os.path.exists(path):
                return path

    return None


def clean_filename_to_prompt(filename: str) -> str:
    """
    Cleans an MP3 filename to extract an inspiring prompt for image generation.
    Removes file extensions, leading track numbers, common audio tags,
    and punctuation, replacing separators with spaces.
    """
    # Remove extension
    name, _ = os.path.splitext(filename)

    # Remove bracketed and parenthesized info like [Official Audio], (Lyrics), (2026 Remix), [128kbps]
    name = re.sub(r"\[[^\]]*\]", "", name)
    name = re.sub(r"\([^\)]*\)", "", name)

    # Strip any combination of leading dates (YYYY-MM-DD/YYYY-MM) and track numbers at the beginning
    while True:
        # Match leading date e.g. YYYY-MM-DD or YYYY-MM
        new_name = re.sub(r"^\d{4}[\-_]\d{2}([\-_]\d{2})?[\s\.\-_]*", "", name)
        if new_name != name:
            name = new_name
            continue

        # Match leading track numbers or individual numbers
        new_name = re.sub(r"^\d+[\s\.\-_]*", "", name)
        if new_name != name:
            name = new_name
            continue

        break

    # Replace underscores, dashes, dots, and other separators with spaces
    name = re.sub(r"[\-_.]", " ", name)

    # Clean up double/multiple spaces
    name = re.sub(r"\s+", " ", name).strip()

    # If the name ends up empty or just "mp3", return a default generic term
    if not name or name.lower() == "mp3":
        return "abstract music visualization"

    return name
