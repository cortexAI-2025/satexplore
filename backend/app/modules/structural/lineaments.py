"""
Structural geology module: lineament extraction, fault detection,
fracture density mapping.
"""
import os
from pathlib import Path
import numpy as np
import rasterio
from rasterio.transform import from_bounds
import cv2
from scipy.ndimage import gaussian_filter, label
from loguru import logger


class LineamentExtractor:
    """Extract linear features (lineaments / faults) from a raster using edge detection."""

    def extract(
        self,
        raster_path: str,
        output_dir: str,
        band_index: int = 1,
        canny_low: int = 30,
        canny_high: int = 100,
        sobel_kernel: int = 3,
        density_sigma: float = 5.0,
    ) -> dict:
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        with rasterio.open(raster_path) as src:
            data = src.read(band_index).astype(np.float32)
            meta = src.meta.copy()
            height, width = src.height, src.width

        # Normalize to 0-255 for OpenCV
        data_norm = self._normalize_uint8(data)

        # --- Canny edge detection ---
        canny_edges = cv2.Canny(data_norm, canny_low, canny_high)

        # --- Sobel edge detection ---
        sobel_x = cv2.Sobel(data_norm, cv2.CV_32F, 1, 0, ksize=sobel_kernel)
        sobel_y = cv2.Sobel(data_norm, cv2.CV_32F, 0, 1, ksize=sobel_kernel)
        sobel_mag = np.sqrt(sobel_x**2 + sobel_y**2).astype(np.float32)
        sobel_norm = self._normalize_float(sobel_mag)

        # --- Hough line transform for lineament detection ---
        lineament_mask = self._hough_lineaments(canny_edges, height, width)

        # --- Fracture density (Gaussian kernel density of edges) ---
        edge_float = canny_edges.astype(np.float32) / 255.0
        density = gaussian_filter(edge_float, sigma=density_sigma)
        density = self._normalize_float(density)

        # --- Orientation analysis (azimuth map) ---
        azimuth = self._compute_azimuth(sobel_x, sobel_y)

        # Write outputs
        meta_f32 = meta.copy()
        meta_f32.update({"count": 1, "dtype": "float32", "compress": "lzw"})
        meta_u8 = meta.copy()
        meta_u8.update({"count": 1, "dtype": "uint8", "compress": "lzw"})

        canny_path = os.path.join(output_dir, "edges_canny.tif")
        sobel_path = os.path.join(output_dir, "edges_sobel.tif")
        lineament_path = os.path.join(output_dir, "lineaments.tif")
        density_path = os.path.join(output_dir, "lineament_density.tif")
        azimuth_path = os.path.join(output_dir, "lineament_azimuth.tif")

        for path, data_arr, m in [
            (canny_path, (canny_edges > 0).astype(np.uint8), meta_u8),
            (sobel_path, sobel_norm, meta_f32),
            (lineament_path, lineament_mask.astype(np.float32), meta_f32),
            (density_path, density, meta_f32),
            (azimuth_path, azimuth, meta_f32),
        ]:
            with rasterio.open(path, "w", **m) as dst:
                dst.write(data_arr, 1)

        # Compute structural statistics
        n_lineaments = int(np.sum(lineament_mask > 0))
        stats = self._structural_stats(lineament_mask, canny_edges)

        logger.info(f"Structural extraction: {n_lineaments} lineament pixels detected")
        return {
            "canny_edges": canny_path,
            "sobel_edges": sobel_path,
            "lineaments": lineament_path,
            "lineament_density": density_path,
            "azimuth_map": azimuth_path,
            "statistics": stats,
        }

    def _normalize_uint8(self, data: np.ndarray) -> np.ndarray:
        valid = data[data > 0]
        if valid.size == 0:
            return np.zeros(data.shape, dtype=np.uint8)
        lo, hi = np.percentile(valid, 2), np.percentile(valid, 98)
        if hi == lo:
            return np.zeros(data.shape, dtype=np.uint8)
        norm = np.clip((data - lo) / (hi - lo) * 255, 0, 255)
        return norm.astype(np.uint8)

    def _normalize_float(self, data: np.ndarray) -> np.ndarray:
        lo, hi = data.min(), data.max()
        if hi == lo:
            return np.zeros_like(data, dtype=np.float32)
        return ((data - lo) / (hi - lo)).astype(np.float32)

    def _hough_lineaments(self, edges: np.ndarray, height: int, width: int) -> np.ndarray:
        """Use probabilistic Hough transform to detect linear features."""
        lines = cv2.HoughLinesP(
            edges,
            rho=1,
            theta=np.pi / 180,
            threshold=50,
            minLineLength=max(20, min(height, width) // 50),
            maxLineGap=10,
        )
        lineament_mask = np.zeros((height, width), dtype=np.float32)
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                cv2.line(lineament_mask, (x1, y1), (x2, y2), 1.0, 1)
        return lineament_mask

    def _compute_azimuth(self, sobel_x: np.ndarray, sobel_y: np.ndarray) -> np.ndarray:
        """Compute gradient azimuth (0–180°) from Sobel components."""
        azimuth = np.degrees(np.arctan2(sobel_y, sobel_x)) % 180
        return azimuth.astype(np.float32)

    def _structural_stats(self, lineament_mask: np.ndarray, edges: np.ndarray) -> dict:
        total_pixels = lineament_mask.size
        lineament_pixels = int((lineament_mask > 0).sum())
        edge_pixels = int((edges > 0).sum())

        labeled, n_features = label(lineament_mask > 0)

        return {
            "total_lineament_pixels": lineament_pixels,
            "lineament_density_pct": round(lineament_pixels / total_pixels * 100, 3),
            "edge_pixels": edge_pixels,
            "n_lineament_segments": n_features,
        }
