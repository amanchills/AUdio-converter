from __future__ import annotations

import logging
import math
import subprocess
from pathlib import Path

from pydub import AudioSegment

from app.core.config import settings

logger = logging.getLogger(__name__)


class AlignmentService:
    def align_segment(self, input_audio_path: Path, output_audio_path: Path, target_duration: float) -> Path:
        logger.info("Aligning segment %s to %.3f seconds", input_audio_path.name, target_duration)
        segment = AudioSegment.from_file(input_audio_path)
        current_duration = len(segment) / 1000.0
        if current_duration <= 0:
            raise ValueError(f"Input audio has invalid duration: {input_audio_path}")

        if math.isclose(current_duration, target_duration, rel_tol=0.02, abs_tol=0.05):
            aligned = self._pad_or_trim(segment, target_duration)
            aligned.export(output_audio_path, format="wav")
            return output_audio_path

        if current_duration > target_duration:
            speed_factor = current_duration / target_duration
            self._speed_adjust(input_audio_path, output_audio_path, speed_factor)
            adjusted = AudioSegment.from_file(output_audio_path)
            adjusted = self._pad_or_trim(adjusted, target_duration)
            adjusted.export(output_audio_path, format="wav")
            return output_audio_path

        aligned = self._pad_or_trim(segment, target_duration)
        aligned.export(output_audio_path, format="wav")
        return output_audio_path

    def build_timeline_mix(
        self,
        aligned_segments: list[tuple[Path, float]],
        output_audio_path: Path,
        total_duration: float,
    ) -> Path:
        logger.info("Merging %s aligned segments into final output", len(aligned_segments))
        base_track = AudioSegment.silent(duration=max(int(total_duration * 1000), 1), frame_rate=44100)
        for segment_path, start_seconds in aligned_segments:
            segment_audio = AudioSegment.from_file(segment_path)
            base_track = base_track.overlay(segment_audio, position=int(start_seconds * 1000))
        base_track.export(output_audio_path, format="wav")
        return output_audio_path

    def _speed_adjust(self, input_audio_path: Path, output_audio_path: Path, speed_factor: float) -> None:
        logger.debug("Applying speed factor %.4f to %s", speed_factor, input_audio_path)
        filters = []
        remaining = speed_factor
        while remaining > 2.0:
            filters.append("atempo=2.0")
            remaining /= 2.0
        while remaining < 0.5:
            filters.append("atempo=0.5")
            remaining /= 0.5
        filters.append(f"atempo={remaining:.6f}")
        command = [
            settings.ffmpeg_binary,
            "-y",
            "-i",
            str(input_audio_path),
            "-filter:a",
            ",".join(filters),
            str(output_audio_path),
        ]
        subprocess.run(command, check=True, capture_output=True, text=True)

    @staticmethod
    def _pad_or_trim(segment: AudioSegment, target_duration: float) -> AudioSegment:
        target_ms = max(int(target_duration * 1000), 1)
        current_ms = len(segment)
        if current_ms > target_ms:
            return segment[:target_ms]
        if current_ms < target_ms:
            padding = AudioSegment.silent(duration=target_ms - current_ms, frame_rate=segment.frame_rate)
            return segment + padding
        return segment
