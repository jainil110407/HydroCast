import json
from pathlib import Path
from typing import Any


class DataFileError(Exception):
    """Raised when a project data file is missing or invalid."""


def load_json_file(path: Path) -> dict[str, Any]:
    """Read a JSON object from disk without changing the source file."""
    if not path.is_file():
        raise DataFileError(f"Data file not found: {path}")

    try:
        content = path.read_text(encoding="utf-8")
        data = json.loads(content)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DataFileError(f"Could not read valid JSON from {path}: {error}") from error

    if not isinstance(data, dict):
        raise DataFileError(f"Expected a JSON object at the root of {path}")

    return data


def load_geojson_file(path: Path) -> dict[str, Any]:
    """Read and check the basic structure of a GeoJSON FeatureCollection."""
    data = load_json_file(path)

    if data.get("type") != "FeatureCollection":
        raise DataFileError(f"Expected a GeoJSON FeatureCollection in {path}")

    features = data.get("features")
    if not isinstance(features, list):
        raise DataFileError(f"Expected a 'features' list in {path}")

    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise DataFileError(f"Invalid feature at index {index} in {path}")

        geometry = feature.get("geometry")
        if not isinstance(geometry, dict) or not isinstance(
            geometry.get("type"), str
        ):
            raise DataFileError(f"Invalid geometry at feature {index} in {path}")

        if not isinstance(feature.get("properties"), dict):
            raise DataFileError(f"Invalid properties at feature {index} in {path}")

    return data