"""
Spectral anomaly detection using statistical and RX (Reed-Xiaoli) algorithms.
"""
import os
from pathlib import Path
import numpy as np
import rasterio
from sklearn.covariance import MinCovDet
from loguru import logger


class AnomalyDetector:
    """
    Detect pixels that deviate significantly from the local spectral background.
    Implements the RX detector (Mahalanobis distance) and a simpler Z-score method.
    """

    def detect(
        self,
        raster_path: str,
        output_dir: str,
        method: str = "rx",
        threshold_percentile: float = 97.0,
        subsample: int = 50_000,
    ) -> dict:
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        with rasterio.open(raster_path) as src:
            stack = src.read().astype(np.float32)
            meta = src.meta.copy()
            height, width = src.height, src.width

        n_bands = stack.shape[0]
        pixels = stack.reshape(n_bands, -1).T   # (N, bands)
        valid_mask = np.all(pixels > 0, axis=1)
        valid_pixels = pixels[valid_mask]

        if valid_pixels.shape[0] < 10:
            logger.warning("Too few valid pixels for anomaly detection")
            return {"anomaly_map": None, "threshold": None}

        if method == "rx":
            scores = self._rx_detector(valid_pixels, subsample)
        else:
            scores = self._zscore_detector(valid_pixels)

        # Build full anomaly map
        anomaly_full = np.zeros(height * width, dtype=np.float32)
        anomaly_full[valid_mask] = scores
        anomaly_map = anomaly_full.reshape(height, width)

        # Threshold → binary anomaly mask
        threshold = float(np.percentile(scores, threshold_percentile))
        binary_mask = (anomaly_map >= threshold).astype(np.uint8)

        # Save anomaly score map
        meta_out = meta.copy()
        meta_out.update({"count": 1, "dtype": "float32", "compress": "lzw"})
        score_path = os.path.join(output_dir, "anomaly_score.tif")
        with rasterio.open(score_path, "w", **meta_out) as dst:
            dst.write(anomaly_map, 1)

        # Save binary anomaly mask
        meta_bin = meta.copy()
        meta_bin.update({"count": 1, "dtype": "uint8", "compress": "lzw"})
        mask_path = os.path.join(output_dir, "anomaly_mask.tif")
        with rasterio.open(mask_path, "w", **meta_bin) as dst:
            dst.write(binary_mask, 1)

        anomaly_pct = float(binary_mask.sum()) / binary_mask.size * 100

        logger.info(
            f"Anomaly detection ({method}): threshold={threshold:.4f}, "
            f"anomalous pixels={anomaly_pct:.2f}%"
        )
        return {
            "anomaly_map": score_path,
            "anomaly_mask": mask_path,
            "threshold": threshold,
            "anomalous_pixel_pct": round(anomaly_pct, 3),
        }

    def _rx_detector(self, pixels: np.ndarray, subsample: int) -> np.ndarray:
        """Reed-Xiaoli anomaly detector: Mahalanobis distance from background."""
        # Estimate robust covariance on a subsample
        n = pixels.shape[0]
        idx = np.random.choice(n, min(subsample, n), replace=False)
        sample = pixels[idx]

        try:
            mcd = MinCovDet(support_fraction=0.75, random_state=42)
            mcd.fit(sample)
            scores = mcd.mahalanobis(pixels) ** 0.5
        except Exception as e:
            logger.warning(f"MCD failed ({e}), falling back to standard covariance")
            mean = np.mean(sample, axis=0)
            cov = np.cov(sample.T)
            inv_cov = np.linalg.pinv(cov)
            diff = pixels - mean
            scores = np.sqrt(np.einsum("ij,jk,ik->i", diff, inv_cov, diff))

        return scores.astype(np.float32)

    def _zscore_detector(self, pixels: np.ndarray) -> np.ndarray:
        """Sum of per-band absolute Z-scores as anomaly measure."""
        mean = pixels.mean(axis=0)
        std = pixels.std(axis=0)
        std[std == 0] = 1e-10
        z = np.abs((pixels - mean) / std)
        return z.sum(axis=1).astype(np.float32)
