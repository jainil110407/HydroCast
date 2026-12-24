from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class SafeRouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_node_id: int = Field(strict=True)
    destination_node_id: int = Field(strict=True)


class RouteDetails(BaseModel):
    road_ids: list[str]
    geometry: dict[str, Any] | None
    distance_m: float
    risk_category: str | None = None
    risk_assessment_status: Literal["unavailable"] = "unavailable"


class SafeRouteResponse(BaseModel):
    status: Literal["distance_only"]
    route: RouteDetails
    warnings: list[str]