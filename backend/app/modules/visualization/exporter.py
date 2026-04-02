"""
Export rasters to GeoJSON, PNG tiles, and styled maps for the frontend.
"""
import os
import json
from pathlib import Path
from typing import Optional
import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.warp import transform_bounds
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from loguru import logger

# Color maps per layer type
COLORMAPS = {
    "prospectivity": "RdYlGn",
    "anomaly":       "hot_r",
    "cluster":       "tab20",
    "lineaments":    "Greys",
    "indices":       "RdBu_r",
    "default":       "viridis",
}


class RasterExporter:

    def to_png(
        self,
        raster_path: str,
        output_path: str,
        colormap: str = "viridis",
        title: str = "",
        figsize: tuple = (10, 8),
    ) -> str:
        """Export a single-band raster to a PNG overview image."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        with rasterio.open(raster_path) as src:
            data = src.read(1).astype(np.float32)
            bounds = src.bounds

        valid = data[data != 0]
        if valid.size == 0:
            logger.warning(f"Empty raster: {raster_path}")
            return ""

        vmin, vmax = np.percentile(valid, 2), np.percentile(valid, 98)

        fig, ax = plt.subplots(figsize=figsize)
        extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]
        im = ax.imshow(data, cmap=colormap, vmin=vmin, vmax=vmax, extent=extent, origin="upper")
        plt.colorbar(im, ax=ax, fraction=0.03)
        ax.set_title(title or Path(raster_path).stem, fontsize=12, fontweight="bold")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(fig)

        logger.debug(f"PNG exported → {output_path}")
        return output_path

    def to_geojson(
        self,
        raster_path: str,
        output_path: str,
        threshold: Optional[float] = None,
        simplify_tolerance: float = 0.001,
    ) -> str:
        """Vectorize a raster mask to GeoJSON polygons."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        with rasterio.open(raster_path) as src:
            data = src.read(1)
            transform = src.transform
            crs = src.crs

        if threshold is not None:
            mask = (data >= threshold).astype(np.uint8)
        else:
            mask = (data > 0).astype(np.uint8)

        polys = []
        for geom, val in shapes(mask, transform=transform):
            if val == 1:
                polys.append({
                    "type": "Feature",
                    "geometry": geom,
                    "properties": {"value": float(val)},
                })

        geojson = {
            "type": "FeatureCollection",
            "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
            "features": polys,
        }

        with open(output_path, "w") as f:
            json.dump(geojson, f)

        logger.info(f"GeoJSON exported: {len(polys)} features → {output_path}")
        return output_path

    def generate_overview(self, job_dir: str, output_path: str) -> str:
        """Create a multi-panel overview PNG of all key outputs in a job directory."""
        job_path = Path(job_dir)
        key_files = {
            "Prospectivity Score": "prospectivity/prospectivity_score.tif",
            "Anomaly Score":       "anomaly/anomaly_score.tif",
            "Lineament Density":   "structural/lineament_density.tif",
            "PCA Component 1":     "pca/pca_pc1.tif",
        }

        existing = {k: str(job_path / v) for k, v in key_files.items() if (job_path / v).exists()}
        if not existing:
            logger.warning("No output rasters found for overview")
            return ""

        n = len(existing)
        cols = min(n, 2)
        rows = (n + 1) // 2
        fig, axes = plt.subplots(rows, cols, figsize=(cols * 7, rows * 5))
        axes = np.array(axes).flatten()

        for i, (title, path) in enumerate(existing.items()):
            with rasterio.open(path) as src:
                data = src.read(1).astype(np.float32)
                bounds = src.bounds

            valid = data[data != 0]
            vmin = float(np.percentile(valid, 2)) if valid.size > 0 else 0
            vmax = float(np.percentile(valid, 98)) if valid.size > 0 else 1

            cmap_key = "default"
            if "prospectivity" in title.lower():
                cmap_key = "prospectivity"
            elif "anomaly" in title.lower():
                cmap_key = "anomaly"
            elif "lineament" in title.lower():
                cmap_key = "lineaments"

            extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]
            im = axes[i].imshow(data, cmap=COLORMAPS[cmap_key], vmin=vmin, vmax=vmax,
                                extent=extent, origin="upper")
            axes[i].set_title(title, fontsize=11, fontweight="bold")
            plt.colorbar(im, ax=axes[i], fraction=0.03)

        for j in range(i + 1, len(axes)):
            axes[j].set_visible(False)

        fig.suptitle("SatExplore — Analysis Overview", fontsize=14, fontweight="bold")
        plt.tight_layout()
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(fig)

        logger.info(f"Overview PNG → {output_path}")
        return output_path
