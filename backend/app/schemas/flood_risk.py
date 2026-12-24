from pydantic import BaseModel


class FloodRiskResponse(BaseModel):
    status: str
    model_status: str
    prediction_method: str | None
    predictions: list[dict]
    message: str