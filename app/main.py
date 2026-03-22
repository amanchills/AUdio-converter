from __future__ import annotations

import logging
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse

from app.core.config import settings
from app.core.logging_config import configure_logging
from app.services.pipeline_orchestrator import PipelineOrchestrator

configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name)


@app.get("/health")
async def health_check() -> JSONResponse:
    return JSONResponse({"status": "ok"})


@app.post("/translate-video")
async def translate_video(
    video_file: UploadFile = File(...),
    target_language: str = Form(...),
    include_merged_video: bool = Form(default=False),
) -> FileResponse:
    if not target_language.strip():
        raise HTTPException(status_code=400, detail="target_language is required")

    upload_suffix = Path(video_file.filename or "input_video").suffix or ".mp4"
    upload_path = settings.temp_dir / f"upload_{uuid.uuid4().hex}{upload_suffix}"

    try:
        with upload_path.open("wb") as buffer:
            shutil.copyfileobj(video_file.file, buffer)

        orchestrator = PipelineOrchestrator()
        result = await run_in_threadpool(
            orchestrator.process_video,
            upload_path,
            target_language,
            include_merged_video,
        )
        return FileResponse(
            path=result.audio_path,
            media_type="audio/wav",
            filename="final_audio.wav",
        )
    except Exception as exc:
        logger.exception("Video translation failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        if upload_path.exists():
            upload_path.unlink(missing_ok=True)
        await video_file.close()
