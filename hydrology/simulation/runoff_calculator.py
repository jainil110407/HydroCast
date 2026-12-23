"""Estimate catchment runoff with the Rational Method."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from hydrology import config
from hydrology.utils.hydrology_utils import (
    convert_iso_to_timezone,
    ensure_hydrology_dirs,
    load_json,
    save_json,
    validate_non_negative,
)


def normalize_timestamp(timestamp: str) -> str:
    """Validate a timezone-aware ISO-8601 timestamp and return it in local time."""
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("timestamp must be a non-empty ISO-8601 string")

    cleaned = timestamp.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"

    try:
        parsed = datetime.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(f"Invalid ISO-8601 timestamp: {timestamp!r}") from exc

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"timestamp must include a timezone offset: {timestamp!r}")

    return convert_iso_to_timezone(
        cleaned,
        target_tz_name=config.LOCAL_TIMEZONE,
    )


def calculate_runoff(
    location_id: str,
    timestamp: str,
    rainfall_intensity_mm_per_hour: float | None,
    catchment_area_km2: float | None = None,
    runoff_coefficient: float = config.DEFAULT_RUNOFF_COEFFICIENT,
) -> dict[str, Any]:
    """Calculate Rational Method runoff, or report why it cannot be calculated."""
    if not isinstance(location_id, str) or not location_id.strip():
        raise ValueError("location_id must be a non-empty string")

    local_timestamp = normalize_timestamp(timestamp)

    if rainfall_intensity_mm_per_hour is not None:
        rainfall_intensity_mm_per_hour = validate_non_negative(
            rainfall_intensity_mm_per_hour,
            "rainfall_intensity_mm_per_hour",
        )

    coefficient = validate_non_negative(runoff_coefficient, "runoff_coefficient")
    if coefficient > 1.0:
        raise ValueError("runoff_coefficient must be between 0 and 1")

    area = catchment_area_km2
    if area is None:
        area = config.CATCHMENT_AREAS_KM2.get(location_id)

    if area is not None:
        area = validate_non_negative(area, "catchment_area_km2")
        if area == 0:
            raise ValueError("catchment_area_km2 must be greater than 0")

    runoff_rate: float | None = None
    if area is None:
        status = "missing_catchment_area"
    elif rainfall_intensity_mm_per_hour is None:
        status = "missing_rainfall"
    else:
        runoff_rate = round(
            config.RATIONAL_METHOD_CONSTANT
            * coefficient
            * rainfall_intensity_mm_per_hour
            * area,
            6,
        )
        status = "estimated_rational_method"

    return {
        "location_id": location_id,
        "timestamp": local_timestamp,
        "catchment_area_km2": area,
        "runoff_coefficient": coefficient,
        "rainfall_intensity_mm_per_hour": rainfall_intensity_mm_per_hour,
        "runoff_m3_per_second": runoff_rate,
        "status": status,
    }


def build_runoff_output(rainfall_data: dict[str, Any]) -> dict[str, Any]:
    """Convert the rainfall records into the runoff JSON output."""
    rainfall_records = rainfall_data.get("records")
    if not isinstance(rainfall_records, list):
        raise ValueError("rainfall.json must contain a 'records' list")

    runoff_records: list[dict[str, Any]] = []
    status_counts: dict[str, int] = {}

    for index, rainfall_record in enumerate(rainfall_records):
        if not isinstance(rainfall_record, dict):
            raise ValueError(f"Rainfall record {index} must be a JSON object")

        location_id = rainfall_record.get("location_id")
        timestamp = rainfall_record.get("timestamp")
        intensity = rainfall_record.get("rainfall_intensity_mm_per_hour")

        result = calculate_runoff(
            location_id=location_id,
            timestamp=timestamp,
            rainfall_intensity_mm_per_hour=intensity,
        )

        # Preserve the rainfall provenance for downstream consumers.
        for key in ("data_type", "source", "retrieved_at"):
            if key in rainfall_record:
                result[key] = rainfall_record[key]

        runoff_records.append(result)
        status_counts[result["status"]] = status_counts.get(result["status"], 0) + 1

    return {
        "metadata": {
            "module": "hydrology.simulation.runoff_calculator",
            "formula": "Q = 0.278 * C * I * A",
            "units": {
                "catchment_area_km2": "km^2",
                "rainfall_intensity_mm_per_hour": "mm/hour",
                "runoff_m3_per_second": "m^3/second",
            },
            "runoff_coefficient_note": (
                "Uses the configurable land-use assumption in hydrology/config.py; "
                "it is not a field measurement."
            ),
            "catchment_area_note": (
                "The GIS study-grid area is not a delineated watershed. "
                "Runoff remains null until validated catchment areas are supplied."
            ),
            "method_limit": (
                "Rational Method results are screening estimates, not flood-depth "
                "predictions or calibrated drainage simulations."
            ),
            "record_count": len(runoff_records),
            "status_counts": status_counts,
        },
        "records": runoff_records,
    }


def main() -> None:
    ensure_hydrology_dirs()
    rainfall_data = load_json(config.RAINFALL_OUTPUT_PATH)
    runoff_data = build_runoff_output(rainfall_data)
    save_json(runoff_data, config.RUNOFF_OUTPUT_PATH)

    print(f"Saved runoff output: {config.RUNOFF_OUTPUT_PATH}")
    print(f"Records: {runoff_data['metadata']['record_count']}")
    print(f"Statuses: {runoff_data['metadata']['status_counts']}")


if __name__ == "__main__":
    main()