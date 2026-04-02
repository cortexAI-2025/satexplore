from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional
import uuid

from app.modules.ingestion.copernicus import CopernicusClient
from app.modules.ingestion.landsat import LandsatClient
from app.config import settings

router = APIRouter()


class BBox(BaseModel):
    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float


class SentinelDownloadRequest(BaseModel):
    bbox: BBox
    start_date: str          # "2024-01-01"
    end_date: str            # "2024-03-31"
    platform: str = "Sentinel-2"   # or "Sentinel-1"
    cloud_cover_max: float = 20.0
    product_type: str = "S2MSI2A"  # L2A processed


class LandsatDownloadRequest(BaseModel):
    bbox: BBox
    start_date: str
    end_date: str
    dataset: str = "landsat_ot_c2_l2"  # Collection 2 Level-2


_jobs: dict = {}


@router.post("/sentinel/search")
async def search_sentinel(req: SentinelDownloadRequest):
    """Search available Sentinel products for a given bbox and date range."""
    client = CopernicusClient(settings.copernicus_user, settings.copernicus_password)
    try:
        products = client.search(
            bbox=(req.bbox.min_lon, req.bbox.min_lat, req.bbox.max_lon, req.bbox.max_lat),
            start_date=req.start_date,
            end_date=req.end_date,
            platform=req.platform,
            product_type=req.product_type,
            cloud_cover_max=req.cloud_cover_max,
        )
        return {"count": len(products), "products": products}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post("/sentinel/download")
async def download_sentinel(req: SentinelDownloadRequest, background_tasks: BackgroundTasks):
    """Trigger async download of Sentinel products."""
    job_id = str(uuid.uuid4())
    _jobs[job_id] = {"status": "queued", "progress": 0}

    def _run():
        _jobs[job_id]["status"] = "running"
        client = CopernicusClient(settings.copernicus_user, settings.copernicus_password)
        try:
            paths = client.download(
                bbox=(req.bbox.min_lon, req.bbox.min_lat, req.bbox.max_lon, req.bbox.max_lat),
                start_date=req.start_date,
                end_date=req.end_date,
                platform=req.platform,
                product_type=req.product_type,
                cloud_cover_max=req.cloud_cover_max,
                output_dir=str(settings.data_dir / "sentinel"),
            )
            _jobs[job_id]["status"] = "done"
            _jobs[job_id]["files"] = paths
        except Exception as e:
            _jobs[job_id]["status"] = "error"
            _jobs[job_id]["error"] = str(e)

    background_tasks.add_task(_run)
    return {"job_id": job_id, "status": "queued"}


@router.post("/landsat/download")
async def download_landsat(req: LandsatDownloadRequest, background_tasks: BackgroundTasks):
    """Trigger async download of Landsat products."""
    job_id = str(uuid.uuid4())
    _jobs[job_id] = {"status": "queued", "progress": 0}

    def _run():
        _jobs[job_id]["status"] = "running"
        client = LandsatClient(settings.usgs_username, settings.usgs_token)
        try:
            paths = client.download(
                bbox=(req.bbox.min_lon, req.bbox.min_lat, req.bbox.max_lon, req.bbox.max_lat),
                start_date=req.start_date,
                end_date=req.end_date,
                dataset=req.dataset,
                output_dir=str(settings.data_dir / "landsat"),
            )
            _jobs[job_id]["status"] = "done"
            _jobs[job_id]["files"] = paths
        except Exception as e:
            _jobs[job_id]["status"] = "error"
            _jobs[job_id]["error"] = str(e)

    background_tasks.add_task(_run)
    return {"job_id": job_id, "status": "queued"}


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return _jobs[job_id]
