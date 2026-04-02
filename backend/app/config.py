from pydantic_settings import BaseSettings
from pydantic import Field
from pathlib import Path


class Settings(BaseSettings):
    # App
    app_name: str = "SatExplore"
    app_version: str = "1.0.0"
    debug: bool = False

    # Paths
    data_dir: Path = Path("/data/satexplore")
    output_dir: Path = Path("/data/satexplore/outputs")
    model_dir: Path = Path("/data/satexplore/models")

    # Copernicus / Sentinel
    copernicus_user: str = Field(default="", env="COPERNICUS_USER")
    copernicus_password: str = Field(default="", env="COPERNICUS_PASSWORD")
    copernicus_api_url: str = "https://apihub.copernicus.eu/apihub"

    # USGS / Landsat (EarthExplorer M2M API)
    usgs_username: str = Field(default="", env="USGS_USERNAME")
    usgs_token: str = Field(default="", env="USGS_TOKEN")

    # Redis / Celery
    redis_url: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()

# Ensure directories exist
for d in [settings.data_dir, settings.output_dir, settings.model_dir]:
    d.mkdir(parents=True, exist_ok=True)
