# AIU Tube MVP

## Architecture (MVP)
- **Frontend (Next.js)**
  - Upload/link input, time range picker, options, job list, polling progress, preview/download.
- **Backend (FastAPI)**
  - REST API to create jobs, poll status, fetch results, list recent jobs.
  - Background worker thread per job for video processing.
- **Processing pipeline (FFmpeg + Whisper)**
  1. Download or store source video.
  2. Cut the user-selected 10-minute segment.
  3. Transcribe with Whisper to get segments.
  4. Score candidate windows (speech density + keywords + sentence density - repetition).
  5. Cut highlight clip, convert to 9:16, burn subtitles.

## Folder structure
```
/backend
  /app
    /api         # FastAPI routes
    /models      # Pydantic models
    /services    # Download, transcription, highlight, ffmpeg
    /data        # Job metadata (JSON)
    /uploads     # Uploaded or downloaded source files
    /outputs     # Final mp4 outputs
    /tmp         # Temp segments/transcripts
    main.py      # FastAPI app
  requirements.txt
```

## Backend
### Run locally
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn app.main:app --reload --app-dir backend
```

### Notes
- Requires `ffmpeg`, `whisper` CLI, and `yt-dlp` installed in your PATH for full functionality.
- Outputs are served from `/outputs/{job_id}.mp4`.
- Job metadata stored in `backend/app/data/jobs.json`.

## API Endpoints
- `POST /api/jobs` (multipart/form-data)
  - `source_url` (optional), `file` (optional)
  - `start_time`, `end_time` (seconds)
  - `clip_length` (30 or 60)
  - `subtitle_language` (`ko`, `en`, `ko+en`)
  - `font_style` (`basic`, `bold`, `clean`)
- `GET /api/jobs/{id}`
- `GET /api/jobs/{id}/result`
- `GET /api/jobs?limit=5`
