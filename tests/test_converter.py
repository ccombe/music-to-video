import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from music_to_video.converter import resize_to_1080p, convert_single_track, convert_tracks_in_parallel

class TestConverter(unittest.TestCase):
    @patch("music_to_video.converter.Image.open")
    def test_resize_to_1080p_skips_if_already_correct(self, mock_image_open):
        mock_img = MagicMock()
        mock_img.size = (1920, 1080)
        mock_image_open.return_value.__enter__.return_value = mock_img
        
        resize_to_1080p("dummy.jpg")
        mock_img.resize.assert_not_called()
        mock_img.save.assert_not_called()

    @patch("music_to_video.converter.Image.open")
    def test_resize_to_1080p_resizes_if_incorrect(self, mock_image_open):
        mock_img = MagicMock()
        mock_img.size = (1000, 1000)
        mock_resized = MagicMock()
        mock_img.resize.return_value = mock_resized
        mock_image_open.return_value.__enter__.return_value = mock_img
        
        from PIL import Image
        resize_to_1080p("dummy.jpg")
        mock_img.resize.assert_called_once()
        mock_resized.save.assert_called_once_with("dummy.jpg", "JPEG", quality=95)

    @patch("music_to_video.converter.resize_to_1080p")
    @patch("subprocess.run")
    def test_convert_single_track_success(self, mock_run, mock_resize):
        mock_run.return_value = MagicMock(returncode=0)
        
        res = convert_single_track(
            ffmpeg_path="ffmpeg",
            audio_path="song.mp3",
            image_path="cover.jpg",
            output_path="out.mp4"
        )
        
        self.assertTrue(res["success"])
        self.assertEqual(res["output"], "out.mp4")
        mock_resize.assert_called_once_with("cover.jpg")
        
        # Verify ffmpeg arguments
        called_args = mock_run.call_args[0][0]
        self.assertIn("-c:a", called_args)
        self.assertIn("copy", called_args)
        self.assertIn("-c:v", called_args)
        self.assertIn("libx264", called_args)

    @patch("music_to_video.converter.resize_to_1080p")
    @patch("subprocess.run")
    def test_convert_single_track_failure(self, mock_run, mock_resize):
        import subprocess
        mock_run.side_effect = subprocess.CalledProcessError(
            returncode=1,
            cmd=["ffmpeg"],
            stderr="FFmpeg encoding error description"
        )
        
        res = convert_single_track("ffmpeg", "song.mp3", "cover.jpg", "out.mp4")
        self.assertFalse(res["success"])
        self.assertIn("FFmpeg error", res["error"])

    @patch("music_to_video.converter.convert_single_track")
    def test_convert_tracks_in_parallel(self, mock_convert):
        mock_convert.return_value = {"audio": "song.mp3", "success": True, "output": "out.mp4"}
        
        tasks = [
            {"audio_path": "a1.mp3", "image_path": "i1.jpg", "output_path": "o1.mp4"},
            {"audio_path": "a2.mp3", "image_path": "i2.jpg", "output_path": "o2.mp4"},
        ]
        
        callback_mock = MagicMock()
        results = convert_tracks_in_parallel("ffmpeg", tasks, max_workers=2, callback=callback_mock)
        
        self.assertEqual(len(results), 2)
        self.assertEqual(mock_convert.call_count, 2)
        self.assertEqual(callback_mock.call_count, 2)
