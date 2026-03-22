from __future__ import annotations

from pathlib import Path

from pydub import AudioSegment
from pydub.generators import Sine

from app.services.alignment_service import AlignmentService


def test_align_segment_pads_short_audio(tmp_path: Path) -> None:
    service = AlignmentService()
    source = tmp_path / "source.wav"
    output = tmp_path / "output.wav"
    Sine(440).to_audio_segment(duration=500).export(source, format="wav")

    service.align_segment(source, output, target_duration=1.0)

    aligned = AudioSegment.from_file(output)
    assert 990 <= len(aligned) <= 1010


def test_build_timeline_mix_matches_requested_length(tmp_path: Path) -> None:
    service = AlignmentService()
    segment_path = tmp_path / "segment.wav"
    final_path = tmp_path / "final.wav"
    AudioSegment.silent(duration=800).export(segment_path, format="wav")

    service.build_timeline_mix([(segment_path, 0.5)], final_path, total_duration=2.0)

    mixed = AudioSegment.from_file(final_path)
    assert 1990 <= len(mixed) <= 2010
