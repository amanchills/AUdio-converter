from __future__ import annotations

import logging
from pathlib import Path

import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings

logger = logging.getLogger(__name__)


class TTSService:
    def __init__(self) -> None:
        if not settings.elevenlabs_api_key or not settings.elevenlabs_voice_id:
            raise ValueError(
                "ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID must be configured to generate speech"
            )
        self.api_key = settings.elevenlabs_api_key
        self.voice_id = settings.elevenlabs_voice_id
        self.model_id = settings.elevenlabs_model_id

    @retry(
        reraise=True,
        stop=stop_after_attempt(settings.max_retries),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(requests.RequestException),
    )
    def synthesize(self, text: str, output_path: Path) -> Path:
        logger.info("Generating TTS audio: %s", output_path)
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
        response = requests.post(
            url,
            headers={
                "xi-api-key": self.api_key,
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
            },
            json={
                "text": text,
                "model_id": self.model_id,
                "voice_settings": {"stability": 0.4, "similarity_boost": 0.8},
            },
            timeout=settings.request_timeout_seconds,
        )
        response.raise_for_status()
        output_path.write_bytes(response.content)
        return output_path
