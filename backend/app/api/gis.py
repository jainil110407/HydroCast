import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter

from app.config import (
    ELEVATION_GEOJSON_PATH,
    FLOOD_AREAS_GEOJSON_PATH,
    ROADS_GEOJSON_PATH,
)
from app.services.data_services import DataFileError, load_geojson_file


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["GIS"])


def _load_layer(path: Path) -> dict[str, Any]:
    try:
        return {
            "status": "available",
            "data": load_geojson_file(path),
        }
    except DataFileError:
        logger.exception("Could not load GIS data file: %s", path.name)
        return {
            "status": "unavailable",
            "data": None,
            "error": "GIS data file is missing or invalid.",
        }


@router.get("/gis")
def get_gis_layers() -> dict[str, Any]:
    """Return the actual GIS GeoJSON layers without changing their properties."""
    return {
        "elevation": _load_layer(ELEVATION_GEOJSON_PATH),
        "roads": _load_layer(ROADS_GEOJSON_PATH),
        "flood_prone_areas": _load_layer(FLOOD_AREAS_GEOJSON_PATH),
    }