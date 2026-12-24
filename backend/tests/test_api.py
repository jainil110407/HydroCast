import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.data_services import DataFileError


@pytest.fixture
def client():
    return TestClient(app)


def make_road(
    road_id: str,
    from_node: int,
    to_node: int,
) -> dict:
    return {
        "type": "Feature",
        "properties": {
            "road_id": road_id,
            "from_node": from_node,
            "to_node": to_node,
            "oneway": True,
            "length_m": 100.0,
        },
        "geometry": {
            "type": "LineString",
            "coordinates": [[73.1, 22.1], [73.2, 22.2]],
        },
    }


def road_collection(*features: dict) -> dict:
    return {
        "type": "FeatureCollection",
        "features": list(features),
    }


def mock_route_roads(monkeypatch, *features: dict) -> None:
    monkeypatch.setattr(
        "app.api.routes.load_geojson_file",
        lambda _path: road_collection(*features),
    )


def test_health_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_rainfall_endpoint_returns_records(client):
    response = client.get("/api/rainfall")

    assert response.status_code == 200
    assert isinstance(response.json()["records"], list)


def test_hydrology_endpoint_returns_each_component(client):
    response = client.get("/api/hydrology")

    assert response.status_code == 200
    assert set(response.json()) == {
        "runoff",
        "drainage",
        "water_accumulation",
    }


def test_missing_runoff_does_not_hide_other_hydrology(monkeypatch, client):
    def load_component(path):
        if path.name == "runoff.json":
            raise DataFileError("Missing test data")
        return {"records": []}

    monkeypatch.setattr("app.api.hydrology.load_json_file", load_component)

    response = client.get("/api/hydrology")
    data = response.json()

    assert response.status_code == 200
    assert data["runoff"]["status"] == "unavailable"
    assert data["drainage"]["status"] == "available"


def test_gis_endpoint_returns_actual_layers(client):
    response = client.get("/api/gis")

    assert response.status_code == 200
    for layer in response.json().values():
        assert layer["status"] == "available"
        assert layer["data"]["type"] == "FeatureCollection"


def test_missing_gis_layer_does_not_hide_other_layers(monkeypatch, client):
    def load_layer(path):
        if path.name == "elevation.geojson":
            raise DataFileError("Missing test data")
        return {"type": "FeatureCollection", "features": []}

    monkeypatch.setattr("app.api.gis.load_geojson_file", load_layer)

    response = client.get("/api/gis")
    data = response.json()

    assert response.status_code == 200
    assert data["elevation"]["status"] == "unavailable"
    assert data["roads"]["status"] == "available"


def test_flood_risk_reports_model_output(client):
    response = client.get("/api/flood-risk")

    assert response.status_code == 200
    assert response.json()["model_status"] in {"ready", "pending"}
    assert isinstance(response.json()["predictions"], list)


def test_safe_route_returns_distance_only_result(monkeypatch, client):
    mock_route_roads(monkeypatch, make_road("RD_1_2", 1, 2))

    response = client.post(
        "/api/safe-route",
        json={"start_node_id": 1, "destination_node_id": 2},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "distance_only"
    assert data["route"]["road_ids"] == ["RD_1_2"]
    assert data["route"]["risk_assessment_status"] == "unavailable"
    assert data["warnings"]


def test_safe_route_rejects_unknown_node(monkeypatch, client):
    mock_route_roads(monkeypatch, make_road("RD_1_2", 1, 2))

    response = client.post(
        "/api/safe-route",
        json={"start_node_id": 1, "destination_node_id": 999},
    )

    assert response.status_code == 404


def test_safe_route_reports_disconnected_nodes(monkeypatch, client):
    mock_route_roads(
        monkeypatch,
        make_road("RD_1_2", 1, 2),
        make_road("RD_3_4", 3, 4),
    )

    response = client.post(
        "/api/safe-route",
        json={"start_node_id": 1, "destination_node_id": 4},
    )

    assert response.status_code == 422


def test_safe_route_rejects_string_node_ids(client):
    response = client.post(
        "/api/safe-route",
        json={"start_node_id": "1", "destination_node_id": 2},
    )

    assert response.status_code == 422


def test_safe_route_reports_missing_road_file(monkeypatch, client):
    def load_missing_file(_path):
        raise DataFileError("Missing test road data")

    monkeypatch.setattr(
        "app.api.routes.load_geojson_file",
        load_missing_file,
    )

    response = client.post(
        "/api/safe-route",
        json={"start_node_id": 1, "destination_node_id": 2},
    )

    assert response.status_code == 503