import logging

from fastapi import APIRouter

from app.config import FLOOD_RISK_JSON_PATH
from app.schemas.flood_risk import FloodRiskResponse
from app.services.data_services import DataFileError, load_json_file


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Flood Risk"])


@router.get("/flood-risk", response_model=FloodRiskResponse)
def get_flood_risk() -> FloodRiskResponse:
    """Serve the latest AI model flood-risk screening output."""
    try:
        data = load_json_file(FLOOD_RISK_JSON_PATH)
        return FloodRiskResponse(
            status=data["status"],
            model_status=data["model_status"],
            prediction_method=data.get("prediction_method"),
            predictions=data.get("predictions", []),
            message=data["message"],
        )
    except (DataFileError, KeyError, TypeError, ValueError):
        logger.exception("Could not load flood-risk output: %s", FLOOD_RISK_JSON_PATH)
        return FloodRiskResponse(
            status="unavailable",
            model_status="pending",
            prediction_method=None,
            predictions=[],
            message=(
                "AI flood-risk output file is missing or invalid. "
                "Run `python -m ai_model.predict` from the repository root."
            ),
        )