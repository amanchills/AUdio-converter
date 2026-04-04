from __future__ import annotations

import logging
from typing import Iterable

from openai import OpenAI
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.schemas import TranscriptSegment

logger = logging.getLogger(__name__)


class TranslationService:
    def __init__(self) -> None:
        client_kwargs = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            client_kwargs["base_url"] = settings.openai_base_url
        self.client = OpenAI(**client_kwargs)
        self.model = settings.openai_model

    def translate_segments(
        self,
        segments: Iterable[TranscriptSegment],
        target_language: str,
    ) -> list[TranscriptSegment]:
        translated_segments: list[TranscriptSegment] = []
        for segment in segments:
            translated_text = self.translate_text(segment.text, target_language)
            translated_segments.append(
                TranscriptSegment(text=translated_text, start=segment.start, end=segment.end)
            )
        logger.info("Translated %s segments into %s", len(translated_segments), target_language)
        return translated_segments

    @retry(
        reraise=True,
        stop=stop_after_attempt(settings.max_retries),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(Exception),
    )
    def translate_text(self, text: str, target_language: str) -> str:
        logger.debug("Translating segment into %s", target_language)
        completion = self.client.chat.completions.create(
            model=self.model,
            temperature=0.2,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a professional audiovisual translator. Translate the user's text "
                        "into the requested language while preserving meaning, brevity, and spoken naturalness. "
                        "Return only the translated text."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Target language: {target_language}\nText: {text}",
                },
            ],
        )
        translated = completion.choices[0].message.content
        if not translated:
            raise ValueError("Translation API returned empty content")
        return translated.strip()
