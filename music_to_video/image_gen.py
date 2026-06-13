import os
import time
import requests
from google import genai
from google.genai import types
from google.genai.errors import APIError as GeminiAPIError


class ImageGenerator:
    def __init__(self, provider: str = "auto", api_key: str = None):
        """
        Initializes the image generator with a specific provider.
        Supported providers: 'gemini', 'openai', 'stability', or 'auto'.
        """
        self.provider = provider.lower()
        self.api_key = api_key

        # Load keys from environment if not passed explicitly
        self.gemini_key = os.environ.get("GEMINI_API_KEY")
        self.openai_key = os.environ.get("OPENAI_API_KEY")
        self.stability_key = os.environ.get("STABILITY_API_KEY")

        # Auto-detect provider if 'auto'
        if self.provider == "auto":
            if self.api_key:
                # If explicit key passed, we default to gemini
                self.provider = "gemini"
            elif self.gemini_key:
                self.provider = "gemini"
                self.api_key = self.gemini_key
            elif self.openai_key:
                self.provider = "openai"
                self.api_key = self.openai_key
            elif self.stability_key:
                self.provider = "stability"
                self.api_key = self.stability_key
            else:
                raise ValueError(
                    "No API keys found in the environment. Please set at least one of: "
                    "GEMINI_API_KEY, OPENAI_API_KEY, or STABILITY_API_KEY in your .env file."
                )
        else:
            # Explicit provider chosen
            if not self.api_key:
                if self.provider == "gemini":
                    self.api_key = self.gemini_key
                elif self.provider == "openai":
                    self.api_key = self.openai_key
                elif self.provider == "stability":
                    self.api_key = self.stability_key

            if not self.api_key:
                raise ValueError(
                    f"API key for provider '{self.provider}' is missing. "
                    f"Please configure it in your .env file or pass it explicitly."
                )

        # Initialize specific client SDKs
        if self.provider == "gemini":
            self.gemini_client = genai.Client(api_key=self.api_key)
        elif self.provider == "openai":
            from openai import OpenAI

            self.openai_client = OpenAI(api_key=self.api_key)

    def generate(
        self,
        track_name: str,
        output_path: str,
        style_prefix: str = None,
        style_suffix: str = None,
    ) -> str:
        """
        Generates a 16:9 widescreen image based on the track name and saves it to output_path.
        """
        default_prefix = "High-quality professional digital art, album cover style. "
        default_suffix = (
            ", cinematic lighting, vivid colors, highly detailed, 16:9 aspect ratio."
        )

        prefix = style_prefix if style_prefix is not None else default_prefix
        suffix = style_suffix if style_suffix is not None else default_suffix
        prompt = f"{prefix}{track_name}{suffix}"

        if self.provider == "gemini":
            return self._generate_gemini(prompt, output_path)
        elif self.provider == "openai":
            return self._generate_openai(prompt, output_path)
        elif self.provider == "stability":
            return self._generate_stability(prompt, output_path)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")

    def _generate_gemini(self, prompt: str, output_path: str) -> str:
        max_retries = 5
        base_delay = 5

        for attempt in range(max_retries):
            try:
                response = self.gemini_client.models.generate_images(
                    model="imagen-4.0-generate-001",
                    prompt=prompt,
                    config=types.GenerateImagesConfig(
                        aspect_ratio="16:9",
                        number_of_images=1,
                        output_mime_type="image/jpeg",
                    ),
                )

                if not response.generated_images:
                    raise RuntimeError(
                        "Gemini returned success but no images were generated."
                    )

                generated_image = response.generated_images[0]
                generated_image.image.save(output_path)
                time.sleep(3)  # Pacing delay
                return os.path.abspath(output_path)

            except GeminiAPIError as e:
                if e.code == 429 and attempt < max_retries - 1:
                    sleep_time = base_delay * (2**attempt)
                    print(
                        f"\r[yellow][Warning] Gemini rate limited. Retrying in {sleep_time}s... (Attempt {attempt + 1}/{max_retries})[/yellow]",
                        end="",
                        flush=True,
                    )
                    time.sleep(sleep_time)
                    continue
                raise RuntimeError(
                    f"Gemini API Error: {e.message} (Code: {e.code})"
                ) from e
            except Exception as e:
                raise RuntimeError(
                    f"Failed to generate image via Gemini: {str(e)}"
                ) from e

    def _generate_openai(self, prompt: str, output_path: str) -> str:
        max_retries = 3
        base_delay = 5

        for attempt in range(max_retries):
            try:
                # DALL-E 3 supports widescreen size 1792x1024
                response = self.openai_client.images.generate(
                    model="dall-e-3",
                    prompt=prompt,
                    size="1792x1024",
                    quality="standard",
                    n=1,
                )

                image_url = response.data[0].url
                if not image_url:
                    raise RuntimeError(
                        "OpenAI returned success but no image URL was found."
                    )

                # Download image
                img_data = requests.get(image_url).content
                with open(output_path, "wb") as handler:
                    handler.write(img_data)

                time.sleep(2)  # Pacing delay
                return os.path.abspath(output_path)

            except Exception as e:
                # Basic rate limit detection for OpenAI (checks for 'rate' or '429' in error string)
                err_str = str(e).lower()
                if (
                    "rate" in err_str or "429" in err_str
                ) and attempt < max_retries - 1:
                    sleep_time = base_delay * (2**attempt)
                    print(
                        f"\r[yellow][Warning] OpenAI rate limited. Retrying in {sleep_time}s... (Attempt {attempt + 1}/{max_retries})[/yellow]",
                        end="",
                        flush=True,
                    )
                    time.sleep(sleep_time)
                    continue
                raise RuntimeError(f"OpenAI API Error: {str(e)}") from e

    def _generate_stability(self, prompt: str, output_path: str) -> str:
        max_retries = 3
        base_delay = 5
        url = "https://api.stability.ai/v2beta/stable-image/generate/sd3"

        for attempt in range(max_retries):
            try:
                headers = {
                    "authorization": f"Bearer {self.api_key}",
                    "accept": "image/*",
                }
                files = {
                    "prompt": (None, prompt),
                    "aspect_ratio": (None, "16:9"),
                    "output_format": (None, "jpeg"),
                }

                response = requests.post(url, headers=headers, files=files)

                if response.status_code == 200:
                    with open(output_path, "wb") as f:
                        f.write(response.content)
                    return os.path.abspath(output_path)

                # Rate limit handling (HTTP 429)
                if response.status_code == 429 and attempt < max_retries - 1:
                    sleep_time = base_delay * (2**attempt)
                    print(
                        f"\r[yellow][Warning] Stability AI rate limited. Retrying in {sleep_time}s... (Attempt {attempt + 1}/{max_retries})[/yellow]",
                        end="",
                        flush=True,
                    )
                    time.sleep(sleep_time)
                    continue

                raise RuntimeError(
                    f"Stability AI Error {response.status_code}: {response.text}"
                )

            except Exception as e:
                if attempt < max_retries - 1:
                    sleep_time = base_delay * (2**attempt)
                    time.sleep(sleep_time)
                    continue
                raise RuntimeError(
                    f"Failed to generate image via Stability AI: {str(e)}"
                ) from e
