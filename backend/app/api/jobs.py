from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.models.jobs import JobCreateRequest, JobResponse, JobResultResponse, JobListResponse
from app.services.jobs import JobService


def router(job_service: JobService) -> APIRouter:
    api = APIRouter()

    @api.post("/jobs", response_model=JobResponse)
    async def create_job(
        source_url: str | None = Form(default=None),
        file: UploadFile | None = File(default=None),
        start_time: int = Form(...),
        end_time: int = Form(...),
        clip_length: int = Form(...),
        subtitle_language: str = Form(...),
        font_style: str = Form(...),
    ) -> JobResponse:
        if not source_url and not file:
            raise HTTPException(status_code=400, detail="source_url or file is required")
        if source_url and file:
            raise HTTPException(status_code=400, detail="Provide either source_url or file")

        request = JobCreateRequest(
            source_url=source_url,
            start_time=start_time,
            end_time=end_time,
            clip_length=clip_length,
            subtitle_language=subtitle_language,
            font_style=font_style,
        )

        try:
            return await job_service.create_job(request, file)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/jobs/{job_id}", response_model=JobResponse)
    async def get_job(job_id: str) -> JobResponse:
        job_service.cleanup_expired()
        job = job_service.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return job

    @api.get("/jobs/{job_id}/result", response_model=JobResultResponse)
    async def get_result(job_id: str) -> JobResultResponse:
        job_service.cleanup_expired()
        result = job_service.get_result(job_id)
        if not result:
            raise HTTPException(status_code=404, detail="Result not found")
        return result

    @api.get("/jobs", response_model=JobListResponse)
    async def list_jobs(limit: int = 5) -> JobListResponse:
        job_service.cleanup_expired()
        return JobListResponse(jobs=job_service.list_jobs(limit=limit))

    return api
