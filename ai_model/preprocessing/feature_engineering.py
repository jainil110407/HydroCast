import math
from datetime import datetime, timezone
from typing import Any


def _number(value: Any, field_name: str, issues: list[str]) -> float | None:
    if value is None:
        return None

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        issues.append(f"invalid_number: {field_name}={value!r}")
        return None

    number = float(value)
    if not math.isfinite(number):
        issues.append(f"invalid_number: {field_name}={value!r}")
        return None

    return number


def _timestamp_key(value: Any) -> str | None:
    if not isinstance(value, str):
        return None

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None

    if parsed.tzinfo is not None:
        return parsed.astimezone(timezone.utc).isoformat()

    return parsed.isoformat()


def _index_by_timestamp_and_location(
    records: list[dict[str, Any]],
    source_name: str,
    issues: list[str],
) -> dict[tuple[str, Any], dict[str, Any]]:
    indexed: dict[tuple[str, Any], dict[str, Any]] = {}

    for index, record in enumerate(records):
        key_timestamp = _timestamp_key(record.get("timestamp"))
        if key_timestamp is None:
            issues.append(f"invalid_timestamp: {source_name}[{index}]")
            continue

        key = (key_timestamp, record.get("location_id"))
        if key in indexed:
            issues.append(f"duplicate_timestamp_and_location: {source_name}[{index}]")
            continue

        indexed[key] = record

    return indexed


def _optional_record(
    indexed: dict[tuple[str, Any], dict[str, Any]],
    timestamp_key: str,
    location_id: Any,
) -> dict[str, Any]:
    record = indexed.get((timestamp_key, location_id))
    if record is None:
        record = indexed.get((timestamp_key, None))
    return record or {}


def build_features(inputs: dict[str, Any]) -> dict[str, Any]:
    """Build per-cell, per-time screening features while preserving missing values."""
    issues = list(inputs.get("issues", []))

    rainfall_records = inputs.get("rainfall_records", [])
    runoff_index = _index_by_timestamp_and_location(
        inputs.get("runoff_records", []),
        "runoff",
        issues,
    )
    drainage_index = _index_by_timestamp_and_location(
        inputs.get("drainage_records", []),
        "drainage",
        issues,
    )
    accumulation_index = _index_by_timestamp_and_location(
        inputs.get("water_accumulation_records", []),
        "water_accumulation",
        issues,
    )

    areas_by_cell: dict[str, list[dict[str, Any]]] = {}
    for index, area in enumerate(inputs.get("flood_prone_areas", [])):
        cell_ids = area.get("cell_ids")
        if not isinstance(cell_ids, list):
            issues.append(f"invalid_cell_ids: flood_prone_areas[{index}]")
            continue

        area_details = {
            "area_id": area.get("area_id"),
            "mean_elevation_m": _number(
                area.get("mean_elevation_m"),
                "mean_elevation_m",
                issues,
            ),
            "method": area.get("method"),
            "status": area.get("status"),
        }
        for cell_id in cell_ids:
            if isinstance(cell_id, str):
                areas_by_cell.setdefault(cell_id, []).append(area_details)

    elevation_features = inputs.get("elevation_features", [])
    cells: list[dict[str, Any]] = []
    for index, feature in enumerate(elevation_features):
        cell_id = feature.get("cell_id")
        if not isinstance(cell_id, str):
            issues.append(f"invalid_cell_id: elevation_features[{index}]")
            continue

        cells.append(
            {
                "cell_id": cell_id,
                "elevation_m": _number(
                    feature.get("elevation_m"),
                    "elevation_m",
                    issues,
                ),
                "areas": areas_by_cell.get(cell_id, []),
            }
        )

    rainfall_by_time = _index_by_timestamp_and_location(
        rainfall_records,
        "rainfall",
        issues,
    )

    features: list[dict[str, Any]] = []
    for (timestamp_key, location_id), rainfall in rainfall_by_time.items():
        precipitation = _number(
            rainfall.get("precipitation_mm"),
            "precipitation_mm",
            issues,
        )
        raw_intensity = rainfall.get("rainfall_intensity_mm_per_hour")
        intensity = _number(
            raw_intensity,
            "rainfall_intensity_mm_per_hour",
            issues,
        )

        if intensity is None and raw_intensity is None and precipitation is not None:
            interval_hours = _number(
                rainfall.get("interval_hours"),
                "interval_hours",
                issues,
            )
            if interval_hours is not None and interval_hours > 0:
                intensity = precipitation / interval_hours

        timestamp = rainfall.get("timestamp")
        runoff = _optional_record(runoff_index, timestamp_key, location_id)
        drainage = _optional_record(drainage_index, timestamp_key, location_id)
        accumulation = _optional_record(
            accumulation_index,
            timestamp_key,
            location_id,
        )

        locations = cells or [{"cell_id": None, "elevation_m": None, "areas": []}]
        for cell in locations:
            areas = cell["areas"]
            features.append(
                {
                    "timestamp": timestamp,
                    "location_id": location_id,
                    "cell_id": cell["cell_id"],
                    "elevation_m": cell["elevation_m"],
                    "flood_prone_area_ids": [
                        area["area_id"]
                        for area in areas
                        if isinstance(area.get("area_id"), str)
                    ],
                    "flood_prone_areas": areas,
                    "precipitation_mm": precipitation,
                    "rainfall_intensity_mm_per_hour": intensity,
                    "rainfall_category": rainfall.get("rainfall_category"),
                    "rainfall_data_type": rainfall.get("data_type"),
                    "rainfall_source": rainfall.get("source"),
                    "runoff_m3_per_second": _number(
                        runoff.get("runoff_m3_per_second"),
                        "runoff_m3_per_second",
                        issues,
                    ),
                    "drainage_outflow_m3_per_second": _number(
                        drainage.get("drainage_outflow_m3_per_second"),
                        "drainage_outflow_m3_per_second",
                        issues,
                    ),
                    "network_capacity_m3_per_second": _number(
                        drainage.get("network_capacity_m3_per_second"),
                        "network_capacity_m3_per_second",
                        issues,
                    ),
                    "estimated_accumulation_m3": _number(
                        accumulation.get("estimated_accumulation_m3"),
                        "estimated_accumulation_m3",
                        issues,
                    ),
                }
            )

    return {"features": features, "issues": issues}