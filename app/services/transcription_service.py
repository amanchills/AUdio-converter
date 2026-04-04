from __future__ import annotations

import logging
from pathlib import Path
from threading import Lock

from app.core.config import settings
from app.schemas import TranscriptSegment

logger = logging.getLogger(__name__)


class TranscriptionService:
    _model = None
    _lock = Lock()

    def __init__(self) -> None:
        self.model_name = settings.whisper_model_size
        self.device = settings.whisper_device

    def transcribe(self, audio_path: Path) -> list[TranscriptSegment]:
        logger.info("Transcribing audio with Whisper: %s", audio_path)
        model = self._get_model()
        result = model.transcribe(
            str(audio_path),
            verbose=False,
            word_timestamps=False,
            task="transcribe",
        )
        segments = [
            TranscriptSegment(
                text=segment["text"].strip(),
                start=float(segment["start"]),
                end=float(segment["end"]),
            )
            for segment in result.get("segments", [])
            if segment.get("text", "").strip()
        ]
        logger.info("Generated %s transcript segments", len(segments))
        return segments

    def _get_model(self):
        if self.__class__._model is None:
            with self.__class__._lock:
                if self.__class__._model is None:
                    logger.info("Loading Whisper model '%s' on device '%s'", self.model_name, self.device)
                    import whisper

                    self.__class__._model = whisper.load_model(self.model_name, device=self.device)
        return self.__class__._model
