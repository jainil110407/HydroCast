from pathlib import Path
import os

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "HydroCast API")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

GIS_OUTPUTS_DIR = REPO_ROOT / "gis" / "outputs"
HYDROLOGY_OUTPUTS_DIR = REPO_ROOT / "hydrology" / "outputs"

ELEVATION_GEOJSON_PATH = GIS_OUTPUTS_DIR / "elevation.geojson"
ROADS_GEOJSON_PATH = GIS_OUTPUTS_DIR / "roads.geojson"
FLOOD_AREAS_GEOJSON_PATH = GIS_OUTPUTS_DIR / "flood_prone_areas.geojson"

RAINFALL_JSON_PATH = HYDROLOGY_OUTPUTS_DIR / "rainfall.json"
RUNOFF_JSON_PATH = HYDROLOGY_OUTPUTS_DIR / "runoff.json"
DRAINAGE_JSON_PATH = HYDROLOGY_OUTPUTS_DIR / "drainage.json"
WATER_ACCUMULATION_JSON_PATH = (
    HYDROLOGY_OUTPUTS_DIR / "water_accumulation.json"
)
AI_MODEL_OUTPUTS_DIR = REPO_ROOT / "ai_model" / "outputs"
FLOOD_RISK_JSON_PATH = AI_MODEL_OUTPUTS_DIR / "flood_risk.json"