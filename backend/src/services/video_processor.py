"""
video_processor.py — Free Video Processing Service
Replaces Azure Video Indexer with:
  • yt-dlp   → downloads YouTube video/audio (free, open-source)
  • Whisper  → local speech-to-text transcription (free, runs on CPU)

No API keys required. Everything runs locally.
"""

import logging
import os
import re
import shutil
import tempfile

import whisper
import yt_dlp

logger = logging.getLogger("video_processor")


def find_ffmpeg() -> str:
    """
    Finds ffmpeg on the system. Checks common Windows install locations
    and the system PATH. Returns the directory containing ffmpeg.exe.
    """
    # 1. Check if user set it in .env
    env_path = os.getenv("FFMPEG_LOCATION")
    if env_path and os.path.exists(env_path):
        return env_path

    # 2. Check system PATH
    if shutil.which("ffmpeg"):
        ffmpeg_path = shutil.which("ffmpeg")
        return os.path.dirname(ffmpeg_path)

    # 3. Check common Windows install locations
    common_paths = [
        r"C:\ffmpeg\bin",
        r"C:\Program Files\ffmpeg\bin",
        r"C:\ProgramData\chocolatey\bin",
        os.path.expanduser(r"~\AppData\Local\Microsoft\WinGet\Packages\ffmpeg"),
    ]
    for path in common_paths:
        if os.path.exists(os.path.join(path, "ffmpeg.exe")):
            return path

    # 4. Search PATH directories for ffmpeg.exe
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        if os.path.exists(os.path.join(directory, "ffmpeg.exe")):
            return directory

    return None


class VideoProcessorService:
    """
    Downloads YouTube video and transcribes it locally using Whisper.
    All processing happens on your machine — no cloud costs.
    """

    def __init__(self):
        model_name = os.getenv("WHISPER_MODEL", "base")
        logger.info(f"Loading Whisper model: '{model_name}' (first run downloads ~74MB)...")
        self.whisper_model = whisper.load_model(model_name)
        logger.info("✅ Whisper model loaded.")

        self.temp_dir = os.getenv("TEMP_VIDEO_DIR", "./temp_videos")
        os.makedirs(self.temp_dir, exist_ok=True)

        # Auto-detect ffmpeg location
        self.ffmpeg_location = find_ffmpeg()
        if self.ffmpeg_location:
            logger.info(f"✅ FFmpeg found at: {self.ffmpeg_location}")
        else:
            logger.warning("⚠️  FFmpeg not found — audio conversion may fail")

    # ── Download ──────────────────────────────────────────────────────────────

    def download_audio(self, url: str, video_id: str) -> str:
        """
        Downloads only the audio track from a YouTube video using yt-dlp.
        Audio-only is faster and sufficient for Whisper transcription.

        Returns:
            Path to downloaded .mp3 file
        """
        output_path = os.path.join(self.temp_dir, f"{video_id}.mp3")

        ydl_opts = {
            "format":            "bestaudio/best",
            "outtmpl":           os.path.join(self.temp_dir, f"{video_id}.%(ext)s"),
            "postprocessors":    [{
                "key":            "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
            "quiet":             True,
            "no_warnings":       True,
            "extractor_args":    {
                "youtube": {
                    "player_client": ["android", "web"],
                }
            },
            "http_headers": {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
                )
            },
        }

        # Tell yt-dlp exactly where ffmpeg is
        if self.ffmpeg_location:
            ydl_opts["ffmpeg_location"] = self.ffmpeg_location

        logger.info(f"Downloading audio from: {url}")
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                duration = info.get("duration", 0)
                title    = info.get("title", "Unknown")

            logger.info(f"✅ Download complete: '{title}' ({duration}s)")
            return output_path, {"duration_seconds": duration, "title": title, "platform": "YouTube"}

        except Exception as e:
            raise RuntimeError(f"yt-dlp download failed: {e}")

    # ── Transcribe ────────────────────────────────────────────────────────────

    def transcribe(self, audio_path: str) -> str:
        """
        Transcribes audio to text using OpenAI Whisper (runs locally, free).
        Uses word-level timestamps for better accuracy.

        Returns:
            Full transcript as a single string
        """
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        logger.info(f"Transcribing with Whisper (this may take 1-3 min for a 30s video)...")
        result = self.whisper_model.transcribe(
            audio_path,
            language          = "en",
            verbose           = False,
            word_timestamps   = True,
            condition_on_previous_text = True,
        )

        transcript = result.get("text", "").strip()
        logger.info(f"✅ Transcription complete. Length: {len(transcript)} chars")
        return transcript

    # ── Cleanup ───────────────────────────────────────────────────────────────

    def cleanup(self, video_id: str) -> None:
        """Removes temporary audio files after processing."""
        for ext in ["mp3", "mp4", "webm", "m4a"]:
            path = os.path.join(self.temp_dir, f"{video_id}.{ext}")
            if os.path.exists(path):
                os.remove(path)
                logger.info(f"Cleaned up temp file: {path}")

    # ── Full Pipeline ─────────────────────────────────────────────────────────

    def process(self, url: str, video_id: str) -> dict:
        """
        Full pipeline: download → transcribe → cleanup → return data.

        Returns dict with:
            transcript      — full speech-to-text string
            ocr_text        — empty list (OCR requires video frames; use Whisper only)
            video_metadata  — duration, title, platform
        """
        try:
            audio_path, metadata = self.download_audio(url, video_id)
            transcript = self.transcribe(audio_path)
            self.cleanup(video_id)

            return {
                "transcript":     transcript,
                "ocr_text":       [],   # Whisper covers speech; OCR needs CV (optional upgrade)
                "video_metadata": metadata,
                "local_file_path": None,
            }

        except Exception as e:
            self.cleanup(video_id)
            raise RuntimeError(f"Video processing failed: {e}")
