"""
Atmospheric correction module.

For Sentinel-2 L1C → L2A conversion we rely on sen2cor (external tool).
For already-corrected L2A or Landsat L2, we apply a simple DOS (Dark Object
Subtraction) correction as fallback.
"""
import subprocess
import shutil
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from loguru import logger


class AtmosphericCorrector:
    """Apply atmospheric correction to a multi-band GeoTIFF."""

    def correct(self, input_path: str, output_path: str, method: str = "dos") -> str:
        """
        Parameters
        ----------
        method : "dos"    – Dark Object Subtraction (always available)
                 "sen2cor" – external sen2cor tool (Sentinel-2 L1C only)
        """
        if method == "sen2cor":
            return self._sen2cor(input_path, output_path)
        return self._dos(input_path, output_path)

    # ------------------------------------------------------------------
    def _dos(self, input_path: str, output_path: str) -> str:
        """Dark Object Subtraction: subtract per-band minimum to remove
        additive atmospheric haze."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(input_path) as src:
            meta = src.meta.copy()
            meta.update(dtype="float32", driver="GTiff", compress="lzw")

            with rasterio.open(output_path, "w", **meta) as dst:
                for band_idx in range(1, src.count + 1):
                    data = src.read(band_idx).astype(np.float32)
                    nodata = src.nodata
                    valid = data if nodata is None else data[data != nodata]
                    if valid.size > 0:
                        dark_obj = float(np.percentile(valid[valid > 0], 1)) if (valid > 0).any() else 0.0
                        data = np.clip(data - dark_obj, 0, None)
                    dst.write(data, band_idx)

        logger.info(f"DOS correction → {output_path}")
        return output_path

    def _sen2cor(self, input_path: str, output_path: str) -> str:
        """Run sen2cor CLI (must be installed and on PATH)."""
        if not shutil.which("L2A_Process"):
            logger.warning("sen2cor not found, falling back to DOS")
            return self._dos(input_path, output_path)

        safe_dir = Path(input_path)
        result = subprocess.run(
            ["L2A_Process", str(safe_dir)],
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.returncode != 0:
            raise RuntimeError(f"sen2cor failed: {result.stderr}")

        logger.info("sen2cor correction complete")
        # sen2cor writes output alongside input; copy to output_path
        l2a_path = list(safe_dir.parent.glob("*L2A*.SAFE"))
        if l2a_path:
            shutil.copytree(str(l2a_path[0]), output_path)
        return output_path
