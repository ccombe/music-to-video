import os
import sys
import unittest
from unittest.mock import patch

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from music_to_video.utils import clean_filename_to_prompt, find_ffmpeg


class TestUtils(unittest.TestCase):
    def test_clean_filename_to_prompt(self):
        test_cases = [
            ("01 - Song Title.mp3", "Song Title"),
            ("10_another_song_title.mp3", "another song title"),
            ("01. Track Name [Official Audio].mp3", "Track Name"),
            ("Track Name (Lyrics Video).MP3", "Track Name"),
            ("Song-with-hyphens.mp3", "Song with hyphens"),
            ("12345_Untitled.mp3", "Untitled"),
            ("   [Tag] Clean Track.mp3", "Clean Track"),
            (".mp3", "abstract music visualization"),
            ("2026-06-Back on the saddle.mp3", "Back on the saddle"),
            ("2026_06_14_01_Back on the saddle.mp3", "Back on the saddle"),
            ("12 - 2026-06 - Back on the saddle.mp3", "Back on the saddle"),
        ]
        for filename, expected in test_cases:
            with self.subTest(filename=filename):
                self.assertEqual(clean_filename_to_prompt(filename), expected)

    @patch("shutil.which")
    def test_find_ffmpeg_path_in_env(self, mock_which):
        # Setup mock environment variable
        with patch.dict(os.environ, {"FFMPEG_PATH": "custom/path/ffmpeg"}):
            mock_which.return_value = "custom/path/ffmpeg"
            path = find_ffmpeg()
            self.assertEqual(path, os.path.abspath("custom/path/ffmpeg"))
            mock_which.assert_called_with("custom/path/ffmpeg")

    @patch("shutil.which")
    def test_find_ffmpeg_in_system_path(self, mock_which):
        # Setup which to return path when searching 'ffmpeg'
        with patch.dict(os.environ, {}, clear=True):
            mock_which.side_effect = lambda cmd: (
                "usr/bin/ffmpeg" if cmd == "ffmpeg" else None
            )
            path = find_ffmpeg()
            self.assertEqual(path, os.path.abspath("usr/bin/ffmpeg"))

    @patch("shutil.which")
    @patch("os.path.exists")
    def test_find_ffmpeg_custom_path(self, mock_exists, mock_which):
        mock_which.return_value = None
        mock_exists.return_value = True

        path = find_ffmpeg("my/custom/ffmpeg.exe")
        self.assertEqual(path, os.path.abspath("my/custom/ffmpeg.exe"))
