from __future__ import annotations

import shutil
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import UploadFile

from app.models.jobs import JobCreateRequest, JobResponse, JobResultResponse, JobStatus
from app.services.downloader import download_youtube
from app.services.highlight import Segment, load_segments, select_highlight
from app.services.storage import JobRecord, JobStorage
from app.services.subtitles import resolve_style, write_srt
from app.services.transcription import transcribe
from app.services.video import cut_segment, transcode_vertical

MAX_RANGE_SECONDS = 600


class JobService:
    def __init__(self) -> None:
        root = Path(__file__).resolve().parents[2]
        self.base_dir = root
        self.uploads_dir = root / "uploads"
        self.outputs_dir = root / "outputs"
        self.tmp_dir = root / "tmp"
        self.storage = JobStorage(root / "data")
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.outputs_dir.mkdir(parents=True, exist_ok=True)
        self.tmp_dir.mkdir(parents=True, exist_ok=True)

    async def create_job(self, request: JobCreateRequest, file: Optional[UploadFile]) -> JobResponse:
        self._validate_request(request)
        job_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)

        if file:
            source_name = file.filename or "upload"
            source_path = self.uploads_dir / f"{job_id}-{source_name}"
            with source_path.open("wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            source_type = "upload"
        else:
            source_name = request.source_url or "youtube"
            source_path = self.uploads_dir / f"{job_id}-source"
            source_type = "youtube"

        record = JobRecord(
            id=job_id,
            status=JobStatus.pending,
            progress=0,
            message="Queued",
            created_at=now,
            updated_at=now,
            clip_length=request.clip_length,
            subtitle_language=request.subtitle_language,
            font_style=request.font_style,
            start_time=request.start_time,
            end_time=request.end_time,
            source_type=source_type,
            source_name=source_name,
            source_path=str(source_path),
        )
        self.storage.save(record)

        thread = threading.Thread(target=self._process_job, args=(record, request), daemon=True)
        thread.start()

        return self._to_response(record)

    def get_job(self, job_id: str) -> Optional[JobResponse]:
        record = self.storage.get(job_id)
        if not record:
            return None
        return self._to_response(record)

    def get_result(self, job_id: str) -> Optional[JobResultResponse]:
        record = self.storage.get(job_id)
        if not record:
            return None
        return JobResultResponse(
            id=record.id,
            status=record.status,
            output_url=self._output_url(record),
            highlights=record.highlights,
        )

    def list_jobs(self, limit: int = 5) -> list[JobResponse]:
        records = sorted(self.storage.list(), key=lambda item: item.created_at, reverse=True)
        return [self._to_response(record) for record in records[:limit]]

    def cleanup_expired(self) -> None:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        for record in self.storage.list():
            if record.created_at < cutoff:
                self._delete_record(record)

    def _delete_record(self, record: JobRecord) -> None:
        for path in [record.source_path, record.output_path]:
            if path:
                file_path = Path(path)
                if file_path.exists():
                    file_path.unlink()
        self.storage.delete(record.id)

    def _process_job(self, record: JobRecord, request: JobCreateRequest) -> None:
        try:
            self._update(record, JobStatus.processing, 10, "Downloading source")
            if record.source_type == "youtube":
                downloaded = download_youtube(request.source_url or "", self.uploads_dir / record.id)
                record.source_path = str(downloaded)

            self._update(record, JobStatus.processing, 30, "Preparing segment")
            segment_path = self.tmp_dir / f"{record.id}-segment.mp4"
            cut_segment(Path(record.source_path), segment_path, request.start_time, request.end_time)

            self._update(record, JobStatus.processing, 50, "Transcribing audio")
            transcript_path = transcribe(segment_path, self.tmp_dir / record.id, request.subtitle_language)
            segments = load_segments(transcript_path)

            self._update(record, JobStatus.processing, 70, "Scoring highlights")
            highlight = select_highlight(segments, request.clip_length)

            self._update(record, JobStatus.processing, 80, "Rendering highlight")
            highlight_start = request.start_time + highlight["start"]
            highlight_end = request.start_time + highlight["end"]
            highlight_path = self.tmp_dir / f"{record.id}-highlight.mp4"
            cut_segment(Path(record.source_path), highlight_path, highlight_start, highlight_end)

            subtitle_segments = self._slice_segments(segments, highlight["start"], highlight["end"])
            srt_path = self.tmp_dir / f"{record.id}.srt"
            write_srt(subtitle_segments, srt_path)
            style = resolve_style(request.font_style)

            output_path = self.outputs_dir / f"{record.id}.mp4"
            transcode_vertical(highlight_path, output_path, srt_path, style.ass_style)

            record.output_path = str(output_path)
            record.highlights = highlight
            self._update(record, JobStatus.completed, 100, "Completed")
        except Exception as exc:  # pylint: disable=broad-except
            self._update(record, JobStatus.failed, record.progress, f"Failed: {exc}")

    def _update(self, record: JobRecord, status: JobStatus, progress: int, message: str) -> None:
        record.status = status
        record.progress = progress
        record.message = message
        record.updated_at = datetime.now(timezone.utc)
        self.storage.save(record)

    def _to_response(self, record: JobRecord) -> JobResponse:
        return JobResponse(
            id=record.id,
            status=record.status,
            progress=record.progress,
            message=record.message,
            created_at=record.created_at,
            updated_at=record.updated_at,
            clip_length=record.clip_length,
            subtitle_language=record.subtitle_language,
            font_style=record.font_style,
            start_time=record.start_time,
            end_time=record.end_time,
            source_type=record.source_type,
            source_name=record.source_name,
            output_url=self._output_url(record),
        )

    def _output_url(self, record: JobRecord) -> Optional[str]:
        if record.output_path:
            return f"/outputs/{Path(record.output_path).name}"
        return None

    def _slice_segments(self, segments: list[Segment], start: float, end: float) -> list[Segment]:
        sliced: list[Segment] = []
        for seg in segments:
            if seg.end < start or seg.start > end:
                continue
            new_start = max(seg.start, start) - start
            new_end = min(seg.end, end) - start
            sliced.append(Segment(start=new_start, end=new_end, text=seg.text))
        return sliced

    def _validate_request(self, request: JobCreateRequest) -> None:
        if request.end_time <= request.start_time:
            raise ValueError("end_time must be greater than start_time")
        if request.duration > MAX_RANGE_SECONDS:
            raise ValueError("Selected range exceeds 10 minutes")
        if request.clip_length not in (30, 60):
            raise ValueError("clip_length must be 30 or 60")
        if request.subtitle_language not in ("ko", "en", "ko+en"):
            raise ValueError("subtitle_language must be ko, en, or ko+en")
        if request.font_style not in ("basic", "bold", "clean"):
            raise ValueError("font_style must be basic, bold, or clean")
