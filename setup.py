from setuptools import setup, find_packages

setup(
    name="music_to_video",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "google-genai>=0.1.1",
        "click>=8.1.7",
        "rich>=13.7.0",
        "pillow>=10.2.0",
        "python-dotenv>=1.0.1",
    ],
    entry_points={
        "console_scripts": [
            "music-to-video=music_to_video.cli:cli",
        ],
    },
    python_requires=">=3.9",
)
