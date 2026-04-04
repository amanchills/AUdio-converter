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
        self.compute_type = settings.whisper_compute_type

    def transcribe(self, audio_path: Path) -> list[TranscriptSegment]:
        logger.info("Transcribing audio with Whisper-compatible model: %s", audio_path)
        model = self._get_model()
        segments, _info = model.transcribe(
            str(audio_path),
            beam_size=5,
            vad_filter=True,
        )
        transcript_segments = [
            TranscriptSegment(
                text=segment.text.strip(),
                start=float(segment.start),
                end=float(segment.end),
            )
            for segment in segments
            if segment.text.strip()
        ]
        logger.info("Generated %s transcript segments", len(transcript_segments))
        return transcript_segments

    def _get_model(self):
        if self.__class__._model is None:
            with self.__class__._lock:
                if self.__class__._model is None:
                    logger.info(
                        "Loading faster-whisper model '%s' on device '%s' with compute type '%s'",
                        self.model_name,
                        self.device,
                        self.compute_type,
                    )
                    from faster_whisper import WhisperModel

                    self.__class__._model = WhisperModel(
                        self.model_name,
                        device=self.device,
                        compute_type=self.compute_type,
                    )
        return self.__class__._model
