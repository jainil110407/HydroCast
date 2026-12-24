import json
from pathlib import Path
from typing import Any

try:
    from .. import config
except ImportError:
    import config


def _read_json(path: Path, issues: list[str]) -> Any:
    """Read JSON, recording a missing input while reporting malformed JSON."""
    if not path.is_file():
        issues.append(f"missing_file: {path.name}")
        return None

    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON in {path}: {error}") from error


def _find_records(
    value: Any,
    required_fields: set[str],
) -> list[dict[str, Any]]:
    """Find records by known fields without assuming a JSON wrapper layout."""
    if isinstance(value, list):
        records = [
            item
            for item in value
            if isinstance(item, dict) and required_fields.issubset(item)
        ]
        if records:
            return records

        found: list[dict[str, Any]] = []
        for item in value:
            found.extend(_find_records(item, required_fields))
        return found

    if isinstance(value, dict):
        found = []
        for item in value.values():
            found.extend(_find_records(item, required_fields))
        return found

    return []


def _load_geojson(
    path: Path,
    id_field: str,
    issues: list[str],
) -> list[dict[str, Any]]:
    """Load GeoJSON feature properties, retaining only features with the expected ID."""
    document = _read_json(path, issues)
    if document is None:
        return []

    if not isinstance(document, dict) or not isinstance(document.get("features"), list):
        raise ValueError(f"Expected a GeoJSON FeatureCollection in {path}")

    properties_list: list[dict[str, Any]] = []
    for index, feature in enumerate(document["features"]):
        if not isinstance(feature, dict):
            issues.append(f"invalid_feature: {path.name}[{index}]")
            continue

        properties = feature.get("properties")
        if not isinstance(properties, dict) or not properties.get(id_field):
            issues.append(f"missing_{id_field}: {path.name}[{index}]")
            continue

        properties_list.append(properties)

    return properties_list


def _load_records(
    path: Path,
    required_fields: set[str],
    issues: list[str],
) -> list[dict[str, Any]]:
    document = _read_json(path, issues)
    if document is None:
        return []

    records = _find_records(document, required_fields)
    if not records:
        issues.append(f"no_matching_records: {path.name}")
    return records


def load_inputs() -> dict[str, Any]:
    """Load known GIS and hydrology inputs without replacing null values."""
    issues: list[str] = []

    return {
        "elevation_features": _load_geojson(
            config.ELEVATION_FILE,
            "cell_id",
            issues,
        ),
        "flood_prone_areas": _load_geojson(
            config.FLOOD_PRONE_AREAS_FILE,
            "area_id",
            issues,
        ),
        "rainfall_records": _load_records(
            config.RAINFALL_FILE,
            {"timestamp", "precipitation_mm"},
            issues,
        ),
        "runoff_records": _load_records(
            config.RUNOFF_FILE,
            {"timestamp", "runoff_m3_per_second"},
            issues,
        ),
        "drainage_records": _load_records(
            config.DRAINAGE_FILE,
            {"timestamp", "drainage_outflow_m3_per_second"},
            issues,
        ),
        "water_accumulation_records": _load_records(
            config.WATER_ACCUMULATION_FILE,
            {"timestamp", "estimated_accumulation_m3"},
            issues,
        ),
        "issues": issues,
    }