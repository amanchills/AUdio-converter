# AUdio-converter

Production-ready FastAPI service for translating the spoken audio in a video into a target language while preserving the original segment timeline.

## Features

- Extracts mono WAV audio from an uploaded video with FFmpeg.
- Uses faster-whisper (Whisper-compatible) to produce timestamped transcript segments in the format:

```json
[
  {
    "text": "Hello world",
    "start": 0.0,
    "end": 1.8
  }
]
```

- Translates each segment with an OpenAI-compatible LLM.
- Synthesizes translated speech with ElevenLabs.
- Aligns each TTS segment to the original timing using speed adjustment or silence padding.
- Rebuilds a final `final_audio.wav`-compatible output and can optionally mux it back into the source video.
- Includes modular services, retries, and structured logging.

## Project structure

```text
app/
├── core/
│   ├── config.py
│   └── logging_config.py
├── services/
│   ├── alignment_service.py
│   ├── audio_extractor.py
│   ├── pipeline_orchestrator.py
│   ├── transcription_service.py
│   ├── translation_service.py
│   └── tts_service.py
├── main.py
└── schemas.py
output/
tmp/
tests/
requirements.txt
README.md
```

## Prerequisites

1. Python 3.9+
2. FFmpeg and FFprobe installed and available on `PATH`
3. OpenAI API key for translation
4. ElevenLabs API key and voice ID for speech generation

## Environment variables

Create a `.env` file in the project root:

```env
APP_ENV=development
LOG_LEVEL=INFO
FFMPEG_BINARY=ffmpeg
FFPROBE_BINARY=ffprobe
WHISPER_MODEL_SIZE=base
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
OPENAI_API_KEY=your_openai_key
OPENAI_MODEL=gpt-4o-mini
ELEVENLABS_API_KEY=your_elevenlabs_key
ELEVENLABS_VOICE_ID=your_voice_id
ELEVENLABS_MODEL_ID=eleven_multilingual_v2
REQUEST_TIMEOUT_SECONDS=120
MAX_RETRIES=3
```

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

If you previously hit an `openai-whisper` / `pkg_resources` build error, this project now uses `faster-whisper`, which avoids that installation path on most machines.

## Run the API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API usage

### Health check

```bash
curl http://localhost:8000/health
```

### Translate a video

```bash
curl -X POST "http://localhost:8000/translate-video" \
  -F "video_file=@sample.mp4" \
  -F "target_language=Spanish" \
  -F "include_merged_video=false" \
  --output final_audio.wav
```

The endpoint returns the translated audio file as a WAV stream named `final_audio.wav`.

## Pipeline flow

1. `audio_extractor.py` extracts 16 kHz mono WAV audio from the input video.
2. `transcription_service.py` runs faster-whisper and returns timestamped segments.
3. `translation_service.py` translates each segment into the requested language.
4. `tts_service.py` generates speech audio for each translated segment.
5. `alignment_service.py` compresses or pads each segment to fit the original start/end window.
6. `pipeline_orchestrator.py` overlays each aligned segment onto a silent base track matching the original media duration.
7. The final file is written into `output/` and may optionally be muxed back into a translated video file.

## Production notes

- Use a process manager such as `gunicorn` + `uvicorn.workers.UvicornWorker` for deployment.
- Consider a queue (Celery, Dramatiq, or a cloud job runner) for long-running jobs.
- Persist artifacts to object storage instead of the local filesystem in containerized deployments.
- Use a larger faster-whisper model or GPU inference for better accuracy.
- Add authentication and rate limiting before exposing the API publicly.

## Testing

```bash
pytest
```
