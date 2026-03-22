from __future__ import annotations

import logging
import shutil
import uuid
from pathlib import Path

from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.schemas import TranscriptSegment, TranslationJobResult
from app.services.alignment_service import AlignmentService
from app.services.audio_extractor import AudioExtractor
from app.services.transcription_service import TranscriptionService
from app.services.translation_service import TranslationService
from app.services.tts_service import TTSService

logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    def __init__(
        self,
        audio_extractor: AudioExtractor | None = None,
        transcription_service: TranscriptionService | None = None,
        translation_service: TranslationService | None = None,
        tts_service: TTSService | None = None,
        alignment_service: AlignmentService | None = None,
    ) -> None:
        self.audio_extractor = audio_extractor or AudioExtractor()
        self.transcription_service = transcription_service or TranscriptionService()
        self.translation_service = translation_service or TranslationService()
        self.tts_service = tts_service or TTSService()
        self.alignment_service = alignment_service or AlignmentService()

    @retry(
        reraise=True,
        stop=stop_after_attempt(settings.max_retries),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(Exception),
    )
    def process_video(
        self,
        video_path: Path,
        target_language: str,
        include_merged_video: bool = False,
    ) -> TranslationJobResult:
        job_id = uuid.uuid4().hex
        job_dir = settings.temp_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Starting translation pipeline job %s", job_id)

        extracted_audio_path = job_dir / "source_audio.wav"
        self.audio_extractor.extract_audio(video_path, extracted_audio_path)
        media_duration = self.audio_extractor.get_media_duration(video_path)

        transcript_segments = self.transcription_service.transcribe(extracted_audio_path)
        translated_segments = self.translation_service.translate_segments(transcript_segments, target_language)

        aligned_outputs: list[tuple[Path, float]] = []
        for index, segment in enumerate(translated_segments):
            self._process_segment(index, segment, job_dir, aligned_outputs)

        final_audio_path = settings.output_dir / f"{video_path.stem}_{target_language}_{job_id}.wav"
        self.alignment_service.build_timeline_mix(
            aligned_segments=aligned_outputs,
            output_audio_path=final_audio_path,
            total_duration=media_duration,
        )

        merged_video_path: Path | None = None
        if include_merged_video:
            merged_video_path = settings.output_dir / f"{video_path.stem}_{target_language}_{job_id}.mp4"
            self._merge_audio_with_video(video_path, final_audio_path, merged_video_path)

        logger.info("Pipeline complete for job %s", job_id)
        shutil.rmtree(job_dir, ignore_errors=True)
        return TranslationJobResult(
            audio_path=final_audio_path,
            merged_video_path=merged_video_path,
            duration_seconds=media_duration,
            segment_count=len(translated_segments),
            target_language=target_language,
        )

    def _process_segment(
        self,
        index: int,
        segment: TranscriptSegment,
        job_dir: Path,
        aligned_outputs: list[tuple[Path, float]],
    ) -> None:
        segment_duration = max(segment.end - segment.start, 0.05)
        tts_output_path = job_dir / f"tts_{index:04d}.mp3"
        aligned_output_path = job_dir / f"aligned_{index:04d}.wav"
        self.tts_service.synthesize(segment.text, tts_output_path)
        self.alignment_service.align_segment(tts_output_path, aligned_output_path, segment_duration)
        aligned_outputs.append((aligned_output_path, segment.start))

    @staticmethod
    def _merge_audio_with_video(video_path: Path, audio_path: Path, output_path: Path) -> None:
        import subprocess

        logger.info("Muxing translated audio back into video")
        command = [
            settings.ffmpeg_binary,
            "-y",
            "-i",
            str(video_path),
            "-i",
            str(audio_path),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            str(output_path),
        ]
        subprocess.run(command, check=True, capture_output=True, text=True)
