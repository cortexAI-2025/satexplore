from fastapi import APIRouter, HTTPException
from pathlib import Path
from app.config import settings

router = APIRouter()


@router.get("/outputs/{job_id}")
def list_job_outputs(job_id: str):
    """List all output files produced by a given job."""
    job_dir = settings.output_dir / job_id
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail="Job not found")

    files = []
    for f in sorted(job_dir.rglob("*")):
        if f.is_file():
            files.append({
                "name": f.name,
                "path": str(f.relative_to(settings.output_dir)),
                "size_kb": round(f.stat().st_size / 1024, 1),
                "url": f"/outputs/{f.relative_to(settings.output_dir)}",
            })
    return {"job_id": job_id, "files": files}


@router.get("/list")
def list_all_jobs():
    """List all processed jobs."""
    jobs = []
    for d in sorted(settings.output_dir.iterdir()):
        if d.is_dir():
            jobs.append({"job_id": d.name, "file_count": len(list(d.rglob("*")))})
    return {"jobs": jobs}
