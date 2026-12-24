import logging

from fastapi import APIRouter, HTTPException

from app.config import RAINFALL_JSON_PATH
from app.services.data_services import DataFileError, load_json_file


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Hydrology"])


@router.get("/rainfall")
def get_rainfall() -> dict:
    """Return the existing rainfall JSON without changing its structure."""
    try:
        return load_json_file(RAINFALL_JSON_PATH)
    except DataFileError as error:
        logger.exception("Could not load rainfall data")
        raise HTTPException(
            status_code=503,
            detail="Rainfall data is missing or invalid.",
        ) from error