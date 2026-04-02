"""
Principal Component Analysis (PCA) and Independent Component Analysis (ICA)
for multispectral anomaly detection.
"""
import os
from pathlib import Path
import numpy as np
import rasterio
from sklearn.decomposition import PCA, FastICA
from sklearn.preprocessing import StandardScaler
from loguru import logger


class SpectralPCA:
    """PCA / ICA on a multi-band raster to highlight geochemical anomalies."""

    def run(
        self,
        raster_path: str,
        output_dir: str,
        n_components: int = 6,
        run_ica: bool = True,
    ) -> dict:
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        with rasterio.open(raster_path) as src:
            n_bands = src.count
            height, width = src.height, src.width
            stack = src.read().astype(np.float32)   # (bands, H, W)
            meta = src.meta.copy()

        # Reshape to (pixels, bands)
        pixels = stack.reshape(n_bands, -1).T        # (N, bands)
        valid_mask = np.all(pixels > 0, axis=1)
        valid_pixels = pixels[valid_mask]

        if valid_pixels.shape[0] < n_components:
            logger.warning("Not enough valid pixels for PCA")
            return {"pca_components": [], "ica_components": [], "explained_variance": []}

        # Standardize
        scaler = StandardScaler()
        scaled = scaler.fit_transform(valid_pixels)

        # PCA
        n_comp = min(n_components, n_bands, valid_pixels.shape[0])
        pca = PCA(n_components=n_comp)
        pca_scores = pca.fit_transform(scaled)
        explained = pca.explained_variance_ratio_.tolist()

        pca_paths = []
        for i in range(n_comp):
            component_map = np.zeros(height * width, dtype=np.float32)
            component_map[valid_mask] = pca_scores[:, i]
            component_map = component_map.reshape(height, width)

            out_path = os.path.join(output_dir, f"pca_pc{i+1}.tif")
            meta_out = meta.copy()
            meta_out.update({"count": 1, "dtype": "float32", "compress": "lzw"})
            with rasterio.open(out_path, "w", **meta_out) as dst:
                dst.write(component_map, 1)
            pca_paths.append(out_path)

        result = {
            "pca_components": pca_paths,
            "explained_variance": explained,
            "n_components": n_comp,
        }

        # ICA (optional)
        if run_ica:
            ica = FastICA(n_components=n_comp, random_state=42, max_iter=500)
            try:
                ica_scores = ica.fit_transform(scaled)
                ica_paths = []
                for i in range(n_comp):
                    ic_map = np.zeros(height * width, dtype=np.float32)
                    ic_map[valid_mask] = ica_scores[:, i]
                    ic_map = ic_map.reshape(height, width)

                    out_path = os.path.join(output_dir, f"ica_ic{i+1}.tif")
                    with rasterio.open(out_path, "w", **meta_out) as dst:
                        dst.write(ic_map, 1)
                    ica_paths.append(out_path)
                result["ica_components"] = ica_paths
            except Exception as e:
                logger.warning(f"ICA failed: {e}")
                result["ica_components"] = []

        logger.info(f"PCA complete. Explained variance (PC1-{n_comp}): {[round(v*100,1) for v in explained]}%")
        return result
