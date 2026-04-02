"""
USGS EarthExplorer M2M API — Landsat Collection 2 ingestion.
"""
import os
import json
import requests
from pathlib import Path
from loguru import logger

M2M_API = "https://m2m.cr.usgs.gov/api/api/json/stable"


class LandsatClient:
    def __init__(self, username: str, token: str):
        self.username = username
        self.token = token
        self._api_key: str | None = None

    def _login(self) -> str:
        if self._api_key:
            return self._api_key
        resp = requests.post(
            f"{M2M_API}/login-token",
            json={"username": self.username, "token": self.token},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("errorCode"):
            raise RuntimeError(f"M2M login error: {data['errorMessage']}")
        self._api_key = data["data"]
        return self._api_key

    def _request(self, endpoint: str, payload: dict) -> dict:
        key = self._login()
        resp = requests.post(
            f"{M2M_API}/{endpoint}",
            json=payload,
            headers={"X-Auth-Token": key},
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("errorCode"):
            raise RuntimeError(f"M2M error [{endpoint}]: {data['errorMessage']}")
        return data.get("data", {})

    def search(
        self,
        bbox: tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        dataset: str = "landsat_ot_c2_l2",
        max_results: int = 20,
    ) -> list[dict]:
        min_lon, min_lat, max_lon, max_lat = bbox
        payload = {
            "datasetName": dataset,
            "temporalFilter": {"start": start_date, "end": end_date},
            "spatialFilter": {
                "filterType": "mbr",
                "lowerLeft": {"latitude": min_lat, "longitude": min_lon},
                "upperRight": {"latitude": max_lat, "longitude": max_lon},
            },
            "maxResults": max_results,
            "startingNumber": 1,
        }
        data = self._request("scene-search", payload)
        results = data.get("results", [])
        logger.info(f"Landsat search: {len(results)} scenes found")
        return results

    def download(
        self,
        bbox: tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        dataset: str = "landsat_ot_c2_l2",
        output_dir: str = "/tmp/landsat",
        max_results: int = 5,
    ) -> list[str]:
        os.makedirs(output_dir, exist_ok=True)
        scenes = self.search(bbox, start_date, end_date, dataset, max_results)

        entity_ids = [s["entityId"] for s in scenes]
        if not entity_ids:
            logger.warning("No Landsat scenes found")
            return []

        # Request download URLs
        payload = {
            "datasetName": dataset,
            "entityIds": entity_ids,
            "products": [{"productName": "Bundle", "productCode": "bundle"}],
        }
        download_options = self._request("download-options", payload)

        download_requests = []
        for opt in download_options:
            if opt.get("available"):
                download_requests.append({
                    "entityId": opt["entityId"],
                    "productId": opt["id"],
                })

        if not download_requests:
            logger.warning("No downloadable products available")
            return []

        download_data = self._request("download-request", {"downloads": download_requests})

        paths = []
        for item in download_data.get("availableDownloads", []):
            url = item.get("url")
            if not url:
                continue
            filename = url.split("/")[-1].split("?")[0]
            out_path = os.path.join(output_dir, filename)
            logger.info(f"Downloading {filename}...")
            with requests.get(url, stream=True, timeout=600) as r:
                r.raise_for_status()
                with open(out_path, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            paths.append(out_path)

        return paths
