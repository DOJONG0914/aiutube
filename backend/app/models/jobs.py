from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class JobCreateRequest(BaseModel):
    source_url: Optional[str] = None
    start_time: int = Field(..., ge=0)
    end_time: int = Field(..., ge=0)
    clip_length: int = Field(..., ge=30, le=60)
    subtitle_language: str
    font_style: str

    @property
    def duration(self) -> int:
        return self.end_time - self.start_time


class JobResponse(BaseModel):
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
    output_url: Optional[str] = None


class JobResultResponse(BaseModel):
    id: str
    status: JobStatus
    output_url: Optional[str]
    highlights: Optional[dict]


class JobListResponse(BaseModel):
    jobs: list[JobResponse]
