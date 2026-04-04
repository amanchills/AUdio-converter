from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)


class AudioExtractor:
    def extract_audio(self, video_path: Path, output_audio_path: Path) -> Path:
        logger.info("Extracting audio from video: %s", video_path)
        command = [
            settings.ffmpeg_binary,
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "16000",
            "-ac",
            "1",
            str(output_audio_path),
        ]
        self._run_command(command, "audio extraction")
        return output_audio_path

    def get_media_duration(self, media_path: Path) -> float:
        command = [
            settings.ffprobe_binary,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(media_path),
        ]
        logger.info("Getting media duration for %s", media_path)
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        payload = json.loads(result.stdout)
        return float(payload["format"]["duration"])

    @staticmethod
    def _run_command(command: list[str], step_name: str) -> None:
        logger.debug("Running command for %s: %s", step_name, " ".join(command))
        subprocess.run(command, check=True, capture_output=True, text=True)
