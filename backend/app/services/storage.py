from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Optional

from app.models.jobs import JobStatus


@dataclass
class JobRecord:
    id: str
    status: JobStatus
    progress: int
    message: str
    created_at: datetime
    updated_at: datetime
    clip_length: int
    subtitle_language: str
    font_style: str
    start_time: int
    end_time: int
    source_type: str
    source_name: str
    source_path: str
    output_path: Optional[str] = None
    highlights: Optional[dict] = None


class JobStorage:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.file_path = self.data_dir / "jobs.json"
        self._lock = Lock()
        if not self.file_path.exists():
            self.file_path.write_text("[]", encoding="utf-8")

    def _load(self) -> list[JobRecord]:
        raw = json.loads(self.file_path.read_text(encoding="utf-8"))
        records = []
        for item in raw:
            records.append(
                JobRecord(
                    id=item["id"],
                    status=JobStatus(item["status"]),
                    progress=item["progress"],
                    message=item["message"],
                    created_at=datetime.fromisoformat(item["created_at"]),
                    updated_at=datetime.fromisoformat(item["updated_at"]),
                    clip_length=item["clip_length"],
                    subtitle_language=item["subtitle_language"],
                    font_style=item["font_style"],
                    start_time=item["start_time"],
                    end_time=item["end_time"],
                    source_type=item["source_type"],
                    source_name=item["source_name"],
                    source_path=item["source_path"],
                    output_path=item.get("output_path"),
                    highlights=item.get("highlights"),
                )
            )
        return records

    def _save(self, records: list[JobRecord]) -> None:
        raw = []
        for record in records:
            payload = asdict(record)
            payload["status"] = record.status.value
            payload["created_at"] = record.created_at.isoformat()
            payload["updated_at"] = record.updated_at.isoformat()
            raw.append(payload)
        self.file_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    def list(self) -> list[JobRecord]:
        with self._lock:
            return self._load()

    def save(self, record: JobRecord) -> None:
        with self._lock:
            records = self._load()
            for idx, item in enumerate(records):
                if item.id == record.id:
                    records[idx] = record
                    break
            else:
                records.append(record)
            self._save(records)

    def get(self, job_id: str) -> Optional[JobRecord]:
        with self._lock:
            records = self._load()
            for record in records:
                if record.id == job_id:
                    return record
            return None

    def delete(self, job_id: str) -> None:
        with self._lock:
            records = [record for record in self._load() if record.id != job_id]
            self._save(records)
