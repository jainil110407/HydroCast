import pytest

from app.routing.safe_route import (
    NoRouteError,
    RouteNodeNotFoundError,
    RoutingDataError,
    build_road_graph,
    calculate_shortest_route,
)


def make_road(
    road_id: str,
    from_node: int,
    to_node: int,
    length_m: float,
    oneway: bool = True,
    coordinates: list[list[float]] | None = None,
) -> dict:
    if coordinates is None:
        coordinates = [[73.1, 22.1], [73.2, 22.2]]

    return {
        "type": "Feature",
        "properties": {
            "road_id": road_id,
            "from_node": from_node,
            "to_node": to_node,
            "oneway": oneway,
            "length_m": length_m,
        },
        "geometry": {
            "type": "LineString",
            "coordinates": coordinates,
        },
    }


def make_roads(*features: dict) -> dict:
    return {
        "type": "FeatureCollection",
        "features": list(features),
    }


def test_calculates_shortest_distance_route():
    roads = make_roads(
        make_road("RD_1_2", 1, 2, 80),
        make_road("RD_2_4", 2, 4, 120),
        make_road("RD_1_3", 1, 3, 130),
        make_road("RD_3_4", 3, 4, 120),
    )

    graph = build_road_graph(roads)
    route = calculate_shortest_route(graph, 1, 4)

    assert route["road_ids"] == ["RD_1_2", "RD_2_4"]
    assert route["distance_m"] == 200


def test_oneway_road_cannot_be_traversed_backwards():
    graph = build_road_graph(
        make_roads(make_road("RD_1_2", 1, 2, 80, oneway=True))
    )

    with pytest.raises(NoRouteError):
        calculate_shortest_route(graph, 2, 1)


def test_two_way_road_can_be_traversed_backwards():
    coordinates = [[73.1, 22.1], [73.2, 22.2]]
    graph = build_road_graph(
        make_roads(
            make_road(
                "RD_1_2",
                1,
                2,
                80,
                oneway=False,
                coordinates=coordinates,
            )
        )
    )

    route = calculate_shortest_route(graph, 2, 1)

    assert route["road_ids"] == ["RD_1_2"]
    assert route["geometry"]["coordinates"][0] == list(reversed(coordinates))


def test_disconnected_nodes_have_no_route():
    graph = build_road_graph(
        make_roads(
            make_road("RD_1_2", 1, 2, 80),
            make_road("RD_3_4", 3, 4, 100),
        )
    )

    with pytest.raises(NoRouteError):
        calculate_shortest_route(graph, 1, 4)


def test_unknown_node_is_reported():
    graph = build_road_graph(
        make_roads(make_road("RD_1_2", 1, 2, 80))
    )

    with pytest.raises(RouteNodeNotFoundError):
        calculate_shortest_route(graph, 1, 999)


def test_invalid_oneway_value_is_rejected():
    road = make_road("RD_1_2", 1, 2, 80)
    road["properties"]["oneway"] = "false"

    with pytest.raises(RoutingDataError):
        build_road_graph(make_roads(road))