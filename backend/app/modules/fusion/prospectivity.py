"""
Data fusion engine — combines spectral anomalies, structural geology,
topography, and geophysics into a Mineral Prospectivity Score (MPS).

The scoring model uses a weighted evidence sum normalized to [0, 100].
Weights can be tuned per mineral target.
"""
import os
from pathlib import Path
from typing import Optional
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_bounds
from scipy.ndimage import gaussian_filter
import json
from loguru import logger


# Weight matrices per mineral target (weights must sum to 1.0)
TARGET_WEIGHTS = {
    "gold": {
        "spectral_anomaly": 0.35,
        "clay_alteration":  0.20,
        "iron_oxide":       0.15,
        "lineament_density":0.20,
        "dem_gradient":     0.10,
    },
    "copper": {
        "spectral_anomaly": 0.30,
        "clay_alteration":  0.25,
        "iron_oxide":       0.20,
        "lineament_density":0.15,
        "dem_gradient":     0.10,
    },
    "lithium": {
        "spectral_anomaly": 0.40,
        "clay_alteration":  0.30,
        "iron_oxide":       0.05,
        "lineament_density":0.10,
        "dem_gradient":     0.15,
    },
    "rare_earths": {
        "spectral_anomaly": 0.35,
        "clay_alteration":  0.20,
        "iron_oxide":       0.25,
        "lineament_density":0.10,
        "dem_gradient":     0.10,
    },
}


class ProspectivityEngine:

    def compute(
        self,
        spectral_anomaly_path: Optional[str],
        output_dir: str,
        structural_path: Optional[str] = None,
        dem_path: Optional[str] = None,
        clay_index_path: Optional[str] = None,
        iron_index_path: Optional[str] = None,
        mineral_target: str = "gold",
        smooth_sigma: float = 3.0,
    ) -> dict:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        weights = TARGET_WEIGHTS.get(mineral_target, TARGET_WEIGHTS["gold"])

        # Load reference grid from spectral anomaly (or first available layer)
        ref_path = spectral_anomaly_path
        if ref_path is None or not Path(ref_path).exists():
            logger.warning("No spectral anomaly path; prospectivity scoring skipped")
            return {}

        with rasterio.open(ref_path) as ref:
            ref_meta = ref.meta.copy()
            shape = (ref.height, ref.width)
            ref_transform = ref.transform
            ref_crs = ref.crs

        layers: dict[str, np.ndarray] = {}

        # Load and resample each evidence layer
        def _load_layer(path: Optional[str], name: str) -> np.ndarray:
            if path is None or not Path(path).exists():
                return np.zeros(shape, dtype=np.float32)
            with rasterio.open(path) as src:
                data = src.read(1).astype(np.float32)
                if data.shape != shape:
                    dst = np.zeros(shape, dtype=np.float32)
                    reproject(
                        source=data,
                        destination=dst,
                        src_transform=src.transform,
                        src_crs=src.crs,
                        dst_transform=ref_transform,
                        dst_crs=ref_crs,
                        resampling=Resampling.bilinear,
                    )
                    data = dst
            return self._normalize(data)

        layers["spectral_anomaly"] = _load_layer(spectral_anomaly_path, "spectral_anomaly")
        layers["lineament_density"] = _load_layer(structural_path, "lineament_density")
        layers["clay_alteration"] = _load_layer(clay_index_path, "clay_alteration")
        layers["iron_oxide"] = _load_layer(iron_index_path, "iron_oxide")

        # DEM gradient (slope proxy for structural controls)
        if dem_path and Path(dem_path).exists():
            dem = _load_layer(dem_path, "dem")
            grad_x = np.gradient(dem, axis=1)
            grad_y = np.gradient(dem, axis=0)
            slope = np.sqrt(grad_x**2 + grad_y**2)
            layers["dem_gradient"] = self._normalize(slope)
        else:
            layers["dem_gradient"] = np.zeros(shape, dtype=np.float32)

        # Weighted sum → prospectivity score [0, 100]
        score = np.zeros(shape, dtype=np.float32)
        for layer_name, w in weights.items():
            score += layers.get(layer_name, np.zeros(shape, dtype=np.float32)) * w

        score = score * 100.0

        # Smooth
        if smooth_sigma > 0:
            score = gaussian_filter(score, sigma=smooth_sigma)
            score = np.clip(score, 0, 100)

        # Save score raster
        meta_out = ref_meta.copy()
        meta_out.update({"count": 1, "dtype": "float32", "compress": "lzw"})
        score_path = os.path.join(output_dir, "prospectivity_score.tif")
        with rasterio.open(score_path, "w", **meta_out) as dst:
            dst.write(score, 1)

        # Save high-priority zones (top 10%)
        threshold_90 = float(np.percentile(score[score > 0], 90)) if (score > 0).any() else 50.0
        high_priority = (score >= threshold_90).astype(np.uint8)
        priority_path = os.path.join(output_dir, "high_priority_zones.tif")
        meta_u8 = ref_meta.copy()
        meta_u8.update({"count": 1, "dtype": "uint8", "compress": "lzw"})
        with rasterio.open(priority_path, "w", **meta_u8) as dst:
            dst.write(high_priority, 1)

        # Top zones stats
        stats = self._top_zone_stats(score, ref_transform)

        logger.info(
            f"Prospectivity [{mineral_target}]: score range [{score.min():.1f}, {score.max():.1f}], "
            f"top-10% threshold={threshold_90:.1f}"
        )

        return {
            "prospectivity_score": score_path,
            "high_priority_zones": priority_path,
            "top_threshold": threshold_90,
            "mineral_target": mineral_target,
            "statistics": stats,
            "layer_weights": weights,
        }

    def _normalize(self, data: np.ndarray) -> np.ndarray:
        valid = data[data > 0]
        if valid.size == 0:
            return np.zeros_like(data, dtype=np.float32)
        lo, hi = np.percentile(valid, 2), np.percentile(valid, 98)
        if hi == lo:
            return np.zeros_like(data, dtype=np.float32)
        return np.clip((data - lo) / (hi - lo), 0, 1).astype(np.float32)

    def _top_zone_stats(self, score: np.ndarray, transform) -> dict:
        flat = score.flatten()
        valid = flat[flat > 0]
        if valid.size == 0:
            return {}

        percentiles = [50, 75, 90, 95, 99]
        return {
            "mean_score": float(np.mean(valid)),
            "max_score": float(np.max(valid)),
            "percentiles": {str(p): float(np.percentile(valid, p)) for p in percentiles},
            "high_priority_pct": float((valid >= np.percentile(valid, 90)).mean() * 100),
        }
