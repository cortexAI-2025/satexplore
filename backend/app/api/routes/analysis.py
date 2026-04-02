from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
import uuid

from app.modules.preprocessing.atmospheric import AtmosphericCorrector
from app.modules.preprocessing.normalizer import RasterNormalizer
from app.modules.spectral.indices import SpectralIndices
from app.modules.spectral.pca import SpectralPCA
from app.modules.spectral.anomaly import AnomalyDetector
from app.modules.structural.lineaments import LineamentExtractor
from app.modules.fusion.prospectivity import ProspectivityEngine
from app.config import settings

router = APIRouter()


class AnalysisRequest(BaseModel):
    raster_path: str
    mineral_targets: list[str] = ["gold", "copper", "lithium"]
    run_pca: bool = True
    run_anomaly: bool = True
    run_structural: bool = True


class ProspectivityRequest(BaseModel):
    spectral_anomaly_path: str
    structural_path: Optional[str] = None
    dem_path: Optional[str] = None
    mineral_target: str = "gold"


@router.post("/preprocess")
def preprocess_raster(req: AnalysisRequest):
    """Apply atmospheric correction and normalization to a raster."""
    path = Path(req.raster_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Raster not found: {req.raster_path}")

    job_id = str(uuid.uuid4())
    out_dir = settings.output_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    corrector = AtmosphericCorrector()
    norm = RasterNormalizer()

    corrected_path = corrector.correct(str(path), str(out_dir / "corrected.tif"))
    normalized_path = norm.normalize(corrected_path, str(out_dir / "normalized.tif"))

    return {"job_id": job_id, "corrected": corrected_path, "normalized": normalized_path}


@router.post("/spectral-indices")
def compute_spectral_indices(req: AnalysisRequest):
    """Compute clay, iron, silica and other spectral indices."""
    path = Path(req.raster_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Raster not found: {req.raster_path}")

    job_id = str(uuid.uuid4())
    out_dir = settings.output_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    engine = SpectralIndices()
    results = engine.compute_all(str(path), str(out_dir), req.mineral_targets)

    return {"job_id": job_id, "indices": results}


@router.post("/pca")
def run_pca(req: AnalysisRequest):
    """Run PCA / ICA on multispectral raster to highlight anomalies."""
    path = Path(req.raster_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Raster not found: {req.raster_path}")

    job_id = str(uuid.uuid4())
    out_dir = settings.output_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    pca = SpectralPCA()
    result = pca.run(str(path), str(out_dir))

    return {"job_id": job_id, **result}


@router.post("/anomaly-detection")
def detect_anomalies(req: AnalysisRequest):
    """Detect spectral anomalies using statistical methods."""
    path = Path(req.raster_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Raster not found: {req.raster_path}")

    job_id = str(uuid.uuid4())
    out_dir = settings.output_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    detector = AnomalyDetector()
    result = detector.detect(str(path), str(out_dir))

    return {"job_id": job_id, **result}


@router.post("/structural")
def extract_structural(req: AnalysisRequest):
    """Extract lineaments, faults, and fracture density."""
    path = Path(req.raster_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Raster not found: {req.raster_path}")

    job_id = str(uuid.uuid4())
    out_dir = settings.output_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    extractor = LineamentExtractor()
    result = extractor.extract(str(path), str(out_dir))

    return {"job_id": job_id, **result}


@router.post("/prospectivity")
def compute_prospectivity(req: ProspectivityRequest):
    """Fuse spectral, structural, and topographic data into a prospectivity score."""
    job_id = str(uuid.uuid4())
    out_dir = settings.output_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    engine = ProspectivityEngine()
    result = engine.compute(
        spectral_anomaly_path=req.spectral_anomaly_path,
        structural_path=req.structural_path,
        dem_path=req.dem_path,
        mineral_target=req.mineral_target,
        output_dir=str(out_dir),
    )

    return {"job_id": job_id, **result}


@router.post("/full-pipeline")
def run_full_pipeline(req: AnalysisRequest):
    """Run the complete analysis pipeline: preprocess → indices → PCA → anomaly → structural → prospectivity."""
    path = Path(req.raster_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Raster not found: {req.raster_path}")

    job_id = str(uuid.uuid4())
    out_dir = settings.output_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # Preprocessing
    corrector = AtmosphericCorrector()
    norm = RasterNormalizer()
    corrected = corrector.correct(str(path), str(out_dir / "corrected.tif"))
    normalized = norm.normalize(corrected, str(out_dir / "normalized.tif"))

    # Spectral indices
    indices_engine = SpectralIndices()
    indices = indices_engine.compute_all(normalized, str(out_dir / "indices"), req.mineral_targets)

    # PCA
    pca = SpectralPCA()
    pca_result = pca.run(normalized, str(out_dir / "pca"))

    # Anomaly detection
    detector = AnomalyDetector()
    anomaly_result = detector.detect(normalized, str(out_dir / "anomaly"))

    # Structural analysis
    extractor = LineamentExtractor()
    structural_result = extractor.extract(normalized, str(out_dir / "structural"))

    # Prospectivity fusion
    fusion = ProspectivityEngine()
    prospectivity = fusion.compute(
        spectral_anomaly_path=anomaly_result.get("anomaly_map"),
        structural_path=structural_result.get("lineament_density"),
        mineral_target=req.mineral_targets[0] if req.mineral_targets else "gold",
        output_dir=str(out_dir / "prospectivity"),
    )

    return {
        "job_id": job_id,
        "output_dir": str(out_dir),
        "steps": {
            "preprocessing": {"corrected": corrected, "normalized": normalized},
            "spectral_indices": indices,
            "pca": pca_result,
            "anomaly_detection": anomaly_result,
            "structural": structural_result,
            "prospectivity": prospectivity,
        },
    }
