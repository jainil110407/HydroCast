import logging

from fastapi import APIRouter, HTTPException

from app.config import ROADS_GEOJSON_PATH
from app.routing.safe_route import (
    NoRouteError,
    RouteNodeNotFoundError,
    RoutingDataError,
    build_road_graph,
    calculate_shortest_route,
)
from app.schemas.route import (
    RouteDetails,
    SafeRouteRequest,
    SafeRouteResponse,
)
from app.services.data_services import DataFileError, load_geojson_file


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Routing"])


@router.post("/safe-route", response_model=SafeRouteResponse)
def get_safe_route(request: SafeRouteRequest) -> SafeRouteResponse:
    try:
        road_data = load_geojson_file(ROADS_GEOJSON_PATH)
        graph = build_road_graph(road_data)
        route_data = calculate_shortest_route(
            graph,
            request.start_node_id,
            request.destination_node_id,
        )
    except (DataFileError, RoutingDataError) as error:
        logger.exception("Road routing data is missing or invalid")
        raise HTTPException(
            status_code=503,
            detail="Road routing data is missing or invalid.",
        ) from error
    except RouteNodeNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except NoRouteError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return SafeRouteResponse(
        status="distance_only",
        route=RouteDetails(**route_data),
        warnings=[
            "Flood-risk data is unavailable for these road segments. "
            "This is a shortest-distance route, not a safe-route recommendation."
        ],
    )