import math
from typing import Any

import networkx as nx


class RoutingDataError(ValueError):
    """Raised when GIS road data cannot be used for routing."""


class RouteNodeNotFoundError(ValueError):
    """Raised when a requested node is absent from the road graph."""


class NoRouteError(ValueError):
    """Raised when the requested nodes are disconnected."""


def _is_finite_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def build_road_graph(geojson: dict[str, Any]) -> nx.MultiDiGraph:
    """Build a directed graph from the actual GIS road features."""
    if geojson.get("type") != "FeatureCollection":
        raise RoutingDataError("Road data must be a GeoJSON FeatureCollection.")

    features = geojson.get("features")
    if not isinstance(features, list):
        raise RoutingDataError("Road data must contain a features list.")

    graph = nx.MultiDiGraph()
    seen_road_ids: set[str] = set()

    for index, feature in enumerate(features):
        if not isinstance(feature, dict):
            raise RoutingDataError(f"Road feature {index} is not an object.")

        properties = feature.get("properties")
        geometry = feature.get("geometry")

        if not isinstance(properties, dict) or not isinstance(geometry, dict):
            raise RoutingDataError(f"Road feature {index} lacks properties or geometry.")

        road_id = properties.get("road_id")
        from_node = properties.get("from_node")
        to_node = properties.get("to_node")
        oneway = properties.get("oneway")
        length_m = properties.get("length_m")

        if not isinstance(road_id, str) or not road_id:
            raise RoutingDataError(f"Road feature {index} has an invalid road_id.")
        if road_id in seen_road_ids:
            raise RoutingDataError(f"Duplicate road_id found: {road_id}")
        seen_road_ids.add(road_id)

        if (
            not isinstance(from_node, int)
            or isinstance(from_node, bool)
            or not isinstance(to_node, int)
            or isinstance(to_node, bool)
        ):
            raise RoutingDataError(f"Road {road_id} has invalid node IDs.")

        if not isinstance(oneway, bool):
            raise RoutingDataError(f"Road {road_id} has an invalid oneway value.")

        if not _is_finite_number(length_m) or length_m <= 0:
            raise RoutingDataError(f"Road {road_id} has an invalid length_m.")

        if geometry.get("type") != "LineString":
            raise RoutingDataError(f"Road {road_id} must have LineString geometry.")

        raw_coordinates = geometry.get("coordinates")
        if not isinstance(raw_coordinates, list) or len(raw_coordinates) < 2:
            raise RoutingDataError(f"Road {road_id} has invalid coordinates.")

        coordinates = []
        for coordinate in raw_coordinates:
            if (
                not isinstance(coordinate, list)
                or len(coordinate) < 2
                or not all(_is_finite_number(value) for value in coordinate)
            ):
                raise RoutingDataError(f"Road {road_id} has invalid coordinates.")
            coordinates.append(list(coordinate))

        edge_data = {
            "road_id": road_id,
            "length_m": float(length_m),
            "coordinates": coordinates,
        }

        graph.add_edge(
            from_node,
            to_node,
            key=road_id,
            **edge_data,
        )

        if not oneway:
            graph.add_edge(
                to_node,
                from_node,
                key=road_id,
                **{
                    **edge_data,
                    "coordinates": list(reversed(coordinates)),
                },
            )

    return graph


def calculate_shortest_route(
    graph: nx.MultiDiGraph,
    start_node_id: int,
    destination_node_id: int,
) -> dict[str, Any]:
    """Find the shortest-distance route; this does not assess flood safety."""
    if start_node_id not in graph:
        raise RouteNodeNotFoundError(f"Start node {start_node_id} is not in the road network.")
    if destination_node_id not in graph:
        raise RouteNodeNotFoundError(
            f"Destination node {destination_node_id} is not in the road network."
        )

    try:
        node_path = nx.shortest_path(
            graph,
            source=start_node_id,
            target=destination_node_id,
            weight="length_m",
            method="dijkstra",
        )
    except nx.NetworkXNoPath as error:
        raise NoRouteError(
            f"No road connection exists between nodes {start_node_id} "
            f"and {destination_node_id}."
        ) from error

    road_ids = []
    route_segments = []
    distance_m = 0.0

    for from_node, to_node in zip(node_path, node_path[1:]):
        parallel_edges = graph.get_edge_data(from_node, to_node)
        if not parallel_edges:
            raise RoutingDataError(
                f"Road graph is missing an edge from {from_node} to {to_node}."
            )

        edge = min(
            parallel_edges.values(),
            key=lambda item: (item["length_m"], item["road_id"]),
        )
        road_ids.append(edge["road_id"])
        route_segments.append(edge["coordinates"])
        distance_m += edge["length_m"]

    geometry = None
    if route_segments:
        geometry = {
            "type": "MultiLineString",
            "coordinates": route_segments,
        }

    return {
        "road_ids": road_ids,
        "geometry": geometry,
        "distance_m": distance_m,
    }