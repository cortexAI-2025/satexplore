from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
import uuid

from app.modules.reporting.pdf_generator import ReportGenerator
from app.config import settings

router = APIRouter()


class ReportRequest(BaseModel):
    job_id: str
    zone_name: str
    mineral_targets: list[str] = ["gold", "copper"]
    analyst_name: str = "SatExplore AI"
    include_maps: bool = True
    include_statistics: bool = True
    language: str = "fr"   # "fr" or "en"


@router.post("/generate")
def generate_report(req: ReportRequest):
    """Generate a professional PDF exploration report."""
    job_dir = settings.output_dir / req.job_id
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail=f"Job {req.job_id} not found")

    report_id = str(uuid.uuid4())
    report_path = settings.output_dir / f"report_{report_id}.pdf"

    generator = ReportGenerator(language=req.language)
    generator.generate(
        job_dir=str(job_dir),
        output_path=str(report_path),
        zone_name=req.zone_name,
        mineral_targets=req.mineral_targets,
        analyst_name=req.analyst_name,
        include_maps=req.include_maps,
        include_statistics=req.include_statistics,
    )

    return {
        "report_id": report_id,
        "download_url": f"/outputs/report_{report_id}.pdf",
    }


@router.get("/download/{report_id}")
def download_report(report_id: str):
    path = settings.output_dir / f"report_{report_id}.pdf"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(str(path), media_type="application/pdf", filename=f"satexplore_{report_id}.pdf")
