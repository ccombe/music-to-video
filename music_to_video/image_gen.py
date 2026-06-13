import os
from google import genai
from google.genai import types
from google.genai.errors import APIError

class ImageGenerator:
    def __init__(self, api_key: str = None):
        """
        Initializes the Gemini client.
        If api_key is None, genai.Client() will automatically check the GEMINI_API_KEY environment variable.
        """
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Gemini API Key is missing. Please set the GEMINI_API_KEY environment variable "
                "or pass it explicitly."
            )
        # Initialize client with provided or environment API key
        self.client = genai.Client(api_key=self.api_key)

    def generate(self, track_name: str, output_path: str, style_prefix: str = None, style_suffix: str = None) -> str:
        """
        Generates a 16:9 widescreen image based on the track name and saves it to output_path.
        
        Args:
            track_name: Cleaned name of the track.
            output_path: Path where the generated image should be saved.
            style_prefix: Custom prefix to prepend to the track name prompt.
            style_suffix: Custom suffix to append to the track name prompt.
            
        Returns:
            The absolute path to the saved image.
        """
        # Default styling guidelines to ensure high quality and look suitable for a YouTube video
        default_prefix = "High-quality professional digital art, album cover style. "
        default_suffix = ", cinematic lighting, vivid colors, highly detailed, 16:9 aspect ratio."
        
        prefix = style_prefix if style_prefix is not None else default_prefix
        suffix = style_suffix if style_suffix is not None else default_suffix
        
        # Build the final prompt
        prompt = f"{prefix}{track_name}{suffix}"
        
        import time
        max_retries = 5
        base_delay = 5  # seconds

        for attempt in range(max_retries):
            try:
                # Call Gemini Imagen 4 model
                response = self.client.models.generate_images(
                    model='imagen-4.0-generate-001',
                    prompt=prompt,
                    config=types.GenerateImagesConfig(
                        aspect_ratio='16:9',
                        number_of_images=1,
                        output_mime_type='image/jpeg'
                    )
                )
                
                if not response.generated_images:
                    raise RuntimeError("API response returned success but no images were generated.")
                
                # Save the image using the pillow image object provided in the response
                generated_image = response.generated_images[0]
                generated_image.image.save(output_path)
                
                # Add a small delay between generations to naturally pace requests
                time.sleep(3)
                return os.path.abspath(output_path)
                
            except APIError as e:
                # Code 429 represents Resource exhausted / Rate limit
                if e.code == 429 and attempt < max_retries - 1:
                    sleep_time = base_delay * (2 ** attempt)
                    # Use a carriage return to keep terminal output clean during rich progress
                    print(f"\r[yellow][Warning] Rate limited. Retrying in {sleep_time}s... (Attempt {attempt+1}/{max_retries})[/yellow]", end="", flush=True)
                    time.sleep(sleep_time)
                    continue
                raise RuntimeError(f"Gemini API Error: {e.message} (Code: {e.code})") from e
            except Exception as e:
                raise RuntimeError(f"Failed to generate or save image: {str(e)}") from e
