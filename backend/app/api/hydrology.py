import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter

from app.config import (
    DRAINAGE_JSON_PATH,
    RUNOFF_JSON_PATH,
    WATER_ACCUMULATION_JSON_PATH,
)
from app.services.data_services import DataFileError, load_json_file


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Hydrology"])


def _load_component(path: Path) -> dict[str, Any]:
    try:
        return {
            "status": "available",
            "data": load_json_file(path),
        }
    except DataFileError as error:
        logger.exception("Could not load hydrology data file: %s", path.name)
        return {
            "status": "unavailable",
            "data": None,
            "error": str(error),
        }


@router.get("/hydrology")
def get_hydrology() -> dict[str, Any]:
    """Return each hydrology output with its own availability status."""
    return {
        "runoff": _load_component(RUNOFF_JSON_PATH),
        "drainage": _load_component(DRAINAGE_JSON_PATH),
        "water_accumulation": _load_component(WATER_ACCUMULATION_JSON_PATH),
    }