import os
import sys
import unittest
from unittest.mock import patch, MagicMock
from google.genai.errors import APIError

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from music_to_video.image_gen import ImageGenerator

class TestImageGen(unittest.TestCase):
    @patch("music_to_video.image_gen.genai.Client")
    def test_init_raises_value_error_if_key_missing(self, mock_client_cls):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                ImageGenerator()

    @patch("music_to_video.image_gen.genai.Client")
    def test_init_succeeds_with_env_key(self, mock_client_cls):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test_key"}):
            generator = ImageGenerator()
            self.assertEqual(generator.api_key, "test_key")
            mock_client_cls.assert_called_once_with(api_key="test_key")

    @patch("music_to_video.image_gen.genai.Client")
    @patch("os.path.abspath")
    def test_generate_succeeds(self, mock_abspath, mock_client_cls):
        mock_abspath.side_effect = lambda x: f"/abs/{x}"
        
        # Setup mock client structures
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        
        mock_response = MagicMock()
        mock_image = MagicMock()
        mock_response.generated_images = [mock_image]
        mock_client.models.generate_images.return_value = mock_response
        
        generator = ImageGenerator(api_key="test_key")
        
        # Run generate
        result = generator.generate(
            track_name="Test Song",
            output_path="test_cover.jpg",
            style_prefix="Prefix ",
            style_suffix=" Suffix"
        )
        
        self.assertEqual(result, "/abs/test_cover.jpg")
        mock_client.models.generate_images.assert_called_once()
        mock_image.image.save.assert_called_once_with("test_cover.jpg")

    @patch("music_to_video.image_gen.genai.Client")
    @patch("time.sleep") # mock sleep to make test fast
    def test_generate_retries_on_rate_limit(self, mock_sleep, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        
        # Setup APIError with 429
        class MockAPIError(APIError):
            def __init__(self):
                self.code = 429
                self.message = "Rate limit"
                
        mock_error = MockAPIError()
        
        mock_response = MagicMock()
        mock_image = MagicMock()
        mock_response.generated_images = [mock_image]
        
        # First call fails with 429, second call succeeds
        mock_client.models.generate_images.side_effect = [mock_error, mock_response]
        
        generator = ImageGenerator(api_key="test_key")
        result = generator.generate("Test Song", "test.jpg")
        
        self.assertTrue(result.endswith("test.jpg"))
        self.assertEqual(mock_client.models.generate_images.call_count, 2)
        mock_sleep.assert_any_call(5) # base_delay * (2 ** 0)
