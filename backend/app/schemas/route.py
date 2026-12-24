from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class SafeRouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_node_id: int = Field(strict=True)
    destination_node_id: int = Field(strict=True)


class CoordinateSafeRouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_latitude: float = Field(ge=22.20, le=22.40)
    start_longitude: float = Field(ge=73.05, le=73.35)
    destination_latitude: float = Field(ge=22.20, le=22.40)
    destination_longitude: float = Field(ge=73.05, le=73.35)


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


class CoordinateSafeRouteResponse(BaseModel):
    status: Literal["distance_only"]
    start_node_id: int
    destination_node_id: int
    start_coordinate: dict[str, float]
    destination_coordinate: dict[str, float]
    route: RouteDetails
    warnings: list[str]