"""
Spectral indices for mineral mapping (Sentinel-2 band numbering).

Sentinel-2 band mapping used here:
  B2  → band 2  (Blue, 490 nm)
  B3  → band 3  (Green, 560 nm)
  B4  → band 4  (Red, 665 nm)
  B8  → band 8  (NIR, 842 nm)
  B8A → band 9  (Narrow NIR, 865 nm)
  B11 → band 11 (SWIR1, 1610 nm)
  B12 → band 12 (SWIR2, 2190 nm)
"""
import os
from pathlib import Path
from typing import Optional
import numpy as np
import rasterio
from loguru import logger


# Band indices (1-based) within a standard Sentinel-2 L2A stack
BAND_MAP = {
    "B2": 1,   # Blue
    "B3": 2,   # Green
    "B4": 3,   # Red
    "B8": 4,   # NIR broad
    "B8A": 5,  # NIR narrow
    "B11": 6,  # SWIR1
    "B12": 7,  # SWIR2
}


def _safe_divide(a: np.ndarray, b: np.ndarray, fill: float = 0.0) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        result = np.where(b != 0, a / b, fill)
    return result.astype(np.float32)


class SpectralIndices:
    """Compute mineralogical indices from a multi-band raster."""

    # Map of index name → formula function
    # Each function receives a dict of band arrays keyed by band name
    INDEX_FORMULAS = {
        # ---- Alteration / Clay minerals ----
        "clay_index":   lambda b: _safe_divide(b["B11"], b["B12"]),
        "aloh_index":   lambda b: _safe_divide(b["B11"], b["B8A"]),   # Al-OH (kaolin, muscovite)
        "mgoh_index":   lambda b: _safe_divide(b["B11"] + b["B4"], b["B8A"] + b["B12"]),  # Mg-OH

        # ---- Iron oxides ----
        "iron_index":   lambda b: _safe_divide(b["B4"], b["B2"]),
        "ferric_index": lambda b: _safe_divide(b["B4"], b["B3"]),     # Fe³⁺ goethite
        "ferrous_index":lambda b: _safe_divide(b["B8"], b["B4"]),     # Fe²⁺ chlorite

        # ---- Silica / hydrothermal quartz ----
        "silica_index": lambda b: _safe_divide(b["B11"], b["B8"]),

        # ---- Vegetation / organics suppression ----
        "ndvi":         lambda b: _safe_divide(b["B8"] - b["B4"], b["B8"] + b["B4"]),

        # ---- Generic alteration ----
        "alteration":   lambda b: _safe_divide(b["B4"] + b["B12"], b["B8A"]),

        # ---- Lithium / evaporite proxies ----
        "carbonate_index": lambda b: _safe_divide(b["B12"], b["B11"]),
    }

    # Which indices are most relevant per mineral target
    TARGET_INDICES = {
        "gold":        ["clay_index", "aloh_index", "iron_index", "silica_index", "alteration"],
        "copper":      ["aloh_index", "mgoh_index", "ferric_index", "ferrous_index", "clay_index"],
        "lithium":     ["clay_index", "carbonate_index", "ndvi"],
        "rare_earths": ["iron_index", "alteration", "aloh_index"],
        "all":         list(INDEX_FORMULAS.keys()),
    }

    def compute_all(
        self,
        raster_path: str,
        output_dir: str,
        targets: list[str] = None,
    ) -> dict[str, str]:
        """
        Compute all relevant indices and write each as a single-band GeoTIFF.
        Returns a dict mapping index_name → output file path.
        """
        targets = targets or ["all"]
        needed: set[str] = set()
        for t in targets:
            key = t.lower()
            needed.update(self.TARGET_INDICES.get(key, self.TARGET_INDICES["all"]))

        Path(output_dir).mkdir(parents=True, exist_ok=True)

        with rasterio.open(raster_path) as src:
            bands = {}
            for name, idx in BAND_MAP.items():
                if idx <= src.count:
                    bands[name] = src.read(idx).astype(np.float32)
                else:
                    bands[name] = np.zeros((src.height, src.width), dtype=np.float32)

            meta = src.meta.copy()
            meta.update({"count": 1, "dtype": "float32", "compress": "lzw"})

            result_paths = {}
            for index_name in needed:
                if index_name not in self.INDEX_FORMULAS:
                    continue
                formula = self.INDEX_FORMULAS[index_name]
                try:
                    index_data = formula(bands)
                except Exception as e:
                    logger.warning(f"Index {index_name} failed: {e}")
                    continue

                out_path = os.path.join(output_dir, f"{index_name}.tif")
                with rasterio.open(out_path, "w", **meta) as dst:
                    dst.write(index_data, 1)

                result_paths[index_name] = out_path
                logger.debug(f"Computed {index_name} → {out_path}")

        logger.info(f"Computed {len(result_paths)} spectral indices")
        return result_paths

    def compute_statistics(self, index_path: str) -> dict:
        """Return basic statistics for an index raster."""
        with rasterio.open(index_path) as src:
            data = src.read(1)
            valid = data[data != 0]
            if valid.size == 0:
                return {}
            return {
                "min": float(np.min(valid)),
                "max": float(np.max(valid)),
                "mean": float(np.mean(valid)),
                "std": float(np.std(valid)),
                "p25": float(np.percentile(valid, 25)),
                "p75": float(np.percentile(valid, 75)),
                "p95": float(np.percentile(valid, 95)),
            }
