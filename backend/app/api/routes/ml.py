from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
import uuid

from app.modules.ml.supervised import SupervisedProspector
from app.modules.ml.unsupervised import UnsupervisedClusterer
from app.config import settings

router = APIRouter()


class TrainingRequest(BaseModel):
    raster_path: str
    labels_path: str          # GeoJSON with known mineral occurrences
    model_type: str = "random_forest"   # or "xgboost"
    n_estimators: int = 200
    test_size: float = 0.2
    mineral_target: str = "gold"


class PredictionRequest(BaseModel):
    raster_path: str
    model_id: str
    output_format: str = "geotiff"   # or "geojson"


class ClusterRequest(BaseModel):
    raster_path: str
    algorithm: str = "kmeans"   # or "dbscan"
    n_clusters: int = 8
    eps: float = 0.5            # DBSCAN only
    min_samples: int = 5        # DBSCAN only


@router.post("/train")
def train_model(req: TrainingRequest):
    """Train a supervised model (RF / XGBoost) on labeled mineral occurrence data."""
    raster = Path(req.raster_path)
    labels = Path(req.labels_path)
    if not raster.exists():
        raise HTTPException(status_code=404, detail="Raster not found")
    if not labels.exists():
        raise HTTPException(status_code=404, detail="Labels file not found")

    model_id = str(uuid.uuid4())
    model_path = settings.model_dir / f"{model_id}.joblib"

    prospector = SupervisedProspector(model_type=req.model_type)
    metrics = prospector.train(
        raster_path=str(raster),
        labels_path=str(labels),
        model_path=str(model_path),
        n_estimators=req.n_estimators,
        test_size=req.test_size,
    )

    return {
        "model_id": model_id,
        "model_type": req.model_type,
        "mineral_target": req.mineral_target,
        "metrics": metrics,
        "model_path": str(model_path),
    }


@router.post("/predict")
def predict(req: PredictionRequest):
    """Run inference on a new raster using a trained model."""
    raster = Path(req.raster_path)
    model_path = settings.model_dir / f"{req.model_id}.joblib"

    if not raster.exists():
        raise HTTPException(status_code=404, detail="Raster not found")
    if not model_path.exists():
        raise HTTPException(status_code=404, detail="Model not found")

    job_id = str(uuid.uuid4())
    out_dir = settings.output_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    prospector = SupervisedProspector()
    result = prospector.predict(
        raster_path=str(raster),
        model_path=str(model_path),
        output_dir=str(out_dir),
        output_format=req.output_format,
    )

    return {"job_id": job_id, "prediction_map": result}


@router.post("/cluster")
def cluster(req: ClusterRequest):
    """Unsupervised clustering (K-means / DBSCAN) to identify geological zones."""
    raster = Path(req.raster_path)
    if not raster.exists():
        raise HTTPException(status_code=404, detail="Raster not found")

    job_id = str(uuid.uuid4())
    out_dir = settings.output_dir / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    clusterer = UnsupervisedClusterer(
        algorithm=req.algorithm,
        n_clusters=req.n_clusters,
        eps=req.eps,
        min_samples=req.min_samples,
    )
    result = clusterer.run(raster_path=str(raster), output_dir=str(out_dir))

    return {"job_id": job_id, **result}


@router.get("/models")
def list_models():
    """List all trained models."""
    models = []
    for f in settings.model_dir.glob("*.joblib"):
        models.append({"model_id": f.stem, "path": str(f), "size_mb": round(f.stat().st_size / 1e6, 2)})
    return {"models": models}
