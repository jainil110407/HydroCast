import math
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
    CoordinateSafeRouteRequest,
    CoordinateSafeRouteResponse,
    RouteDetails,
    SafeRouteRequest,
    SafeRouteResponse,
)
from app.services.data_services import DataFileError, load_geojson_file


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Routing"])


def haversine_meters(lat1, lon1, lat2, lon2):
    earth_radius = 6371000

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    value = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    return earth_radius * 2 * math.atan2(
        math.sqrt(value),
        math.sqrt(1 - value),
    )


MAX_SNAP_DISTANCE_M = 500.0


def find_nearest_node(road_data, latitude, longitude):
    nearest = None
    nearest_distance = float("inf")

    for feature in road_data["features"]:
        properties = feature["properties"]
        geometry = feature["geometry"]

        if geometry.get("type") != "LineString":
            continue

        coordinates = geometry["coordinates"]
        candidates = [
            (properties["from_node"], coordinates[0]),
            (properties["to_node"], coordinates[-1]),
        ]

        for node_id, node_coordinate in candidates:
            node_longitude, node_latitude = node_coordinate
            distance = haversine_meters(
                latitude,
                longitude,
                node_latitude,
                node_longitude,
            )

            if distance < nearest_distance:
                nearest_distance = distance
                nearest = (
                    node_id,
                    {
                        "latitude": node_latitude,
                        "longitude": node_longitude,
                    },
                )

    if nearest is None:
        raise RoutingDataError("No routing nodes were found.")

    if nearest_distance > MAX_SNAP_DISTANCE_M:
        raise RouteNodeNotFoundError(
            f"Selected location is {nearest_distance / 1000:.1f} km outside "
            "the loaded GIS road network coverage."
        )

    return nearest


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


@router.post(
    "/safe-route/by-coordinates",
    response_model=CoordinateSafeRouteResponse,
)
def get_safe_route_by_coordinates(
    request: CoordinateSafeRouteRequest,
) -> CoordinateSafeRouteResponse:
    try:
        road_data = load_geojson_file(ROADS_GEOJSON_PATH)
        graph = build_road_graph(road_data)

        start_node_id, start_coordinate = find_nearest_node(
            road_data,
            request.start_latitude,
            request.start_longitude,
        )
        destination_node_id, destination_coordinate = find_nearest_node(
            road_data,
            request.destination_latitude,
            request.destination_longitude,
        )

        route_data = calculate_shortest_route(
            graph,
            start_node_id,
            destination_node_id,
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

    return CoordinateSafeRouteResponse(
        status="distance_only",
        start_node_id=start_node_id,
        destination_node_id=destination_node_id,
        start_coordinate=start_coordinate,
        destination_coordinate=destination_coordinate,
        route=RouteDetails(**route_data),
        warnings=[
            "Flood-risk data is unavailable for these road segments. "
            "This is a shortest-distance route, not a safe-route recommendation."
        ],
    )
