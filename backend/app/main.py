from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.jobs import router as jobs_router
from app.services.jobs import JobService

app = FastAPI(title="AIU Tube MVP API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"]
    ,
    allow_credentials=True,
    allow_methods=["*"]
    ,
    allow_headers=["*"]
)

job_service = JobService()

app.include_router(jobs_router(job_service), prefix="/api")
app.mount("/outputs", StaticFiles(directory=str(job_service.outputs_dir)), name="outputs")


@app.on_event("startup")
async def startup_event() -> None:
    job_service.cleanup_expired()
