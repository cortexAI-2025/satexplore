"""
Unsupervised clustering for geological zone segmentation.
Supports K-means and DBSCAN.
"""
import os
from pathlib import Path
import numpy as np
import rasterio
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler
from loguru import logger


class UnsupervisedClusterer:
    def __init__(
        self,
        algorithm: str = "kmeans",
        n_clusters: int = 8,
        eps: float = 0.5,
        min_samples: int = 5,
    ):
        self.algorithm = algorithm
        self.n_clusters = n_clusters
        self.eps = eps
        self.min_samples = min_samples

    def run(self, raster_path: str, output_dir: str) -> dict:
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        with rasterio.open(raster_path) as src:
            stack = src.read().astype(np.float32)
            meta = src.meta.copy()
            height, width = src.height, src.width

        n_bands = stack.shape[0]
        pixels = stack.reshape(n_bands, -1).T
        valid_mask = np.all(pixels > 0, axis=1)
        valid_pixels = pixels[valid_mask]

        if valid_pixels.shape[0] < self.n_clusters:
            logger.warning("Too few pixels for clustering")
            return {}

        scaler = StandardScaler()
        scaled = scaler.fit_transform(valid_pixels)

        if self.algorithm == "dbscan":
            labels, cluster_info = self._dbscan(scaled)
        else:
            labels, cluster_info = self._kmeans(scaled)

        # Build cluster map
        cluster_map = np.full(height * width, -1, dtype=np.int16)
        cluster_map[valid_mask] = labels
        cluster_map = cluster_map.reshape(height, width)

        # Convert to uint8 for storage (shift -1 → 255, clusters 0+ → 0+)
        display_map = (cluster_map + 1).astype(np.uint8)

        out_path = os.path.join(output_dir, "cluster_map.tif")
        meta_out = meta.copy()
        meta_out.update({"count": 1, "dtype": "uint8", "compress": "lzw"})
        with rasterio.open(out_path, "w", **meta_out) as dst:
            dst.write(display_map, 1)

        # Per-cluster statistics
        cluster_stats = {}
        unique_labels = np.unique(labels)
        for lbl in unique_labels:
            if lbl == -1:
                continue
            mask = labels == lbl
            cluster_pixels = valid_pixels[mask]
            cluster_stats[int(lbl)] = {
                "n_pixels": int(mask.sum()),
                "mean_per_band": cluster_pixels.mean(axis=0).tolist(),
                "std_per_band": cluster_pixels.std(axis=0).tolist(),
            }

        logger.info(f"Clustering ({self.algorithm}): {len(cluster_stats)} clusters found")
        return {
            "cluster_map": out_path,
            "n_clusters": len(cluster_stats),
            "cluster_statistics": cluster_stats,
            **cluster_info,
        }

    def _kmeans(self, scaled: np.ndarray) -> tuple[np.ndarray, dict]:
        model = KMeans(
            n_clusters=self.n_clusters,
            init="k-means++",
            n_init=10,
            random_state=42,
        )
        labels = model.fit_predict(scaled)
        return labels, {"inertia": float(model.inertia_)}

    def _dbscan(self, scaled: np.ndarray) -> tuple[np.ndarray, dict]:
        # DBSCAN on subsample for large datasets
        n = scaled.shape[0]
        if n > 100_000:
            idx = np.random.choice(n, 100_000, replace=False)
            sample = scaled[idx]
        else:
            sample = scaled
            idx = np.arange(n)

        db = DBSCAN(eps=self.eps, min_samples=self.min_samples, n_jobs=-1)
        sample_labels = db.fit_predict(sample)

        # Assign noise label to remaining pixels via nearest centroid
        labels = np.full(n, -1, dtype=np.int16)
        labels[idx] = sample_labels

        n_noise = int((labels == -1).sum())
        n_clusters = len(set(labels.tolist()) - {-1})
        return labels, {"n_noise_pixels": n_noise, "n_clusters_found": n_clusters}
