from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


class TranscriptSegment(BaseModel):
    text: str = Field(..., min_length=1)
    start: float = Field(..., ge=0)
    end: float = Field(..., gt=0)


class TranslationJobResult(BaseModel):
    audio_path: Path
    merged_video_path: Path | None = None
    duration_seconds: float
    segment_count: int
    target_language: str
