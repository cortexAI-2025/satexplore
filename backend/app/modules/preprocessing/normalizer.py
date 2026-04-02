"""
Raster normalization: band scaling, reprojection, clipping.
"""
import numpy as np
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.crs import CRS
from pathlib import Path
from loguru import logger


class RasterNormalizer:
    TARGET_CRS = "EPSG:4326"

    def normalize(self, input_path: str, output_path: str) -> str:
        """Normalize reflectance values to [0, 1] and reproject to WGS-84."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(input_path) as src:
            dst_crs = CRS.from_epsg(4326)
            transform, width, height = calculate_default_transform(
                src.crs, dst_crs, src.width, src.height, *src.bounds
            )
            meta = src.meta.copy()
            meta.update({
                "crs": dst_crs,
                "transform": transform,
                "width": width,
                "height": height,
                "dtype": "float32",
                "compress": "lzw",
            })

            with rasterio.open(output_path, "w", **meta) as dst:
                for band_idx in range(1, src.count + 1):
                    data = src.read(band_idx).astype(np.float32)
                    nodata_val = src.nodata or 0
                    valid_mask = data != nodata_val

                    # Normalize to [0, 1]
                    if valid_mask.any():
                        pct2, pct98 = np.percentile(data[valid_mask], [2, 98])
                        if pct98 > pct2:
                            data = np.clip((data - pct2) / (pct98 - pct2), 0, 1)
                        else:
                            data = np.zeros_like(data)
                    data[~valid_mask] = 0.0

                    reprojected = np.zeros((height, width), dtype=np.float32)
                    reproject(
                        source=data,
                        destination=reprojected,
                        src_transform=src.transform,
                        src_crs=src.crs,
                        dst_transform=transform,
                        dst_crs=dst_crs,
                        resampling=Resampling.bilinear,
                    )
                    dst.write(reprojected, band_idx)

        logger.info(f"Normalized + reprojected → {output_path}")
        return output_path

    def clip_to_bbox(self, input_path: str, output_path: str, bbox: tuple) -> str:
        """Clip raster to bounding box (min_lon, min_lat, max_lon, max_lat)."""
        from rasterio.mask import mask as rasterio_mask
        from shapely.geometry import box
        import json

        min_lon, min_lat, max_lon, max_lat = bbox
        geom = [json.loads(box(min_lon, min_lat, max_lon, max_lat).to_wkt().replace("POLYGON ", "")
                           if False else box(min_lon, min_lat, max_lon, max_lat).to_geojson())]

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(input_path) as src:
            out_image, out_transform = rasterio_mask(src, geom, crop=True)
            meta = src.meta.copy()
            meta.update({
                "transform": out_transform,
                "width": out_image.shape[2],
                "height": out_image.shape[1],
            })
            with rasterio.open(output_path, "w", **meta) as dst:
                dst.write(out_image)

        logger.info(f"Clipped to bbox → {output_path}")
        return output_path
