"""
Copernicus / Sentinel data ingestion via sentinelsat API.
"""
import os
from pathlib import Path
from datetime import datetime
from typing import Optional
from loguru import logger

try:
    from sentinelsat import SentinelAPI, read_geojson, geojson_to_wkt
    from sentinelsat.exceptions import SentinelAPIError
    SENTINELSAT_AVAILABLE = True
except ImportError:
    SENTINELSAT_AVAILABLE = False


class CopernicusClient:
    def __init__(self, user: str, password: str, api_url: str = "https://apihub.copernicus.eu/apihub"):
        self.user = user
        self.password = password
        self.api_url = api_url
        self._api = None

    def _get_api(self):
        if not SENTINELSAT_AVAILABLE:
            raise RuntimeError("sentinelsat not installed")
        if self._api is None:
            self._api = SentinelAPI(self.user, self.password, self.api_url)
        return self._api

    def _bbox_to_wkt(self, bbox: tuple[float, float, float, float]) -> str:
        min_lon, min_lat, max_lon, max_lat = bbox
        return (
            f"POLYGON(({min_lon} {min_lat},{max_lon} {min_lat},"
            f"{max_lon} {max_lat},{min_lon} {max_lat},{min_lon} {min_lat}))"
        )

    def search(
        self,
        bbox: tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        platform: str = "Sentinel-2",
        product_type: str = "S2MSI2A",
        cloud_cover_max: float = 20.0,
    ) -> list[dict]:
        api = self._get_api()
        footprint = self._bbox_to_wkt(bbox)

        kwargs = {
            "area": footprint,
            "date": (start_date.replace("-", ""), end_date.replace("-", "")),
            "platformname": platform,
        }
        if platform == "Sentinel-2":
            kwargs["producttype"] = product_type
            kwargs["cloudcoverpercentage"] = (0, cloud_cover_max)
        elif platform == "Sentinel-1":
            kwargs["producttype"] = "GRD"

        products = api.query(**kwargs)
        result = []
        for pid, meta in products.items():
            result.append({
                "id": pid,
                "title": meta.get("title", ""),
                "ingestion_date": str(meta.get("ingestiondate", "")),
                "cloud_cover": meta.get("cloudcoverpercentage", None),
                "size": meta.get("size", ""),
                "platform": meta.get("platformname", ""),
                "product_type": meta.get("producttype", ""),
            })
        logger.info(f"Found {len(result)} products for {platform}")
        return result

    def download(
        self,
        bbox: tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        platform: str = "Sentinel-2",
        product_type: str = "S2MSI2A",
        cloud_cover_max: float = 20.0,
        output_dir: str = "/tmp/sentinel",
        max_products: int = 5,
    ) -> list[str]:
        api = self._get_api()
        os.makedirs(output_dir, exist_ok=True)
        footprint = self._bbox_to_wkt(bbox)

        kwargs = {
            "area": footprint,
            "date": (start_date.replace("-", ""), end_date.replace("-", "")),
            "platformname": platform,
        }
        if platform == "Sentinel-2":
            kwargs["producttype"] = product_type
            kwargs["cloudcoverpercentage"] = (0, cloud_cover_max)

        products = api.query(**kwargs)
        products_list = list(products.keys())[:max_products]

        downloaded = api.download_all(
            {pid: products[pid] for pid in products_list},
            directory_path=output_dir,
        )

        paths = []
        for pid, info in downloaded.downloaded.items():
            paths.append(info["path"])
            logger.info(f"Downloaded: {info['path']}")

        return paths
