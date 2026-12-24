from fastapi import APIRouter

from app.schemas.flood_risk import FloodRiskResponse


router = APIRouter(prefix="/api", tags=["Flood Risk"])


@router.get("/flood-risk", response_model=FloodRiskResponse)
def get_flood_risk() -> FloodRiskResponse:
    """Report that AI predictions are not yet available."""
    return FloodRiskResponse(
        status="unavailable",
        model_status="pending",
        prediction_method=None,
        predictions=[],
        message=(
            "AI prediction integration is pending; no prediction data "
            "or confirmed output contract is available."
        ),
    )