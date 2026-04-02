from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger

from app.config import settings
from app.api.routes import ingestion, analysis, ml, reports, jobs

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Professional satellite-based mineral prospectivity platform",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount output files for frontend download
settings.output_dir.mkdir(parents=True, exist_ok=True)
app.mount("/outputs", StaticFiles(directory=str(settings.output_dir)), name="outputs")

# Routers
app.include_router(ingestion.router, prefix="/api/ingestion", tags=["Data Ingestion"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["Spectral & Structural Analysis"])
app.include_router(ml.router, prefix="/api/ml", tags=["Machine Learning"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
app.include_router(jobs.router, prefix="/api/jobs", tags=["Jobs"])


@app.get("/api/health")
def health():
    return {"status": "ok", "version": settings.app_version}


@app.on_event("startup")
async def startup():
    logger.info(f"SatExplore v{settings.app_version} started")
