"""Estimate stored water volume with a timestep-based water balance."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from hydrology import config
from hydrology.simulation.runoff_calculator import normalize_timestamp
from hydrology.utils.hydrology_utils import (
    ensure_hydrology_dirs,
    load_json,
    save_json,
    validate_non_negative,
)


def classify_accumulation(volume_m3: float) -> str:
    """Classify simulated volume using configurable screening thresholds."""
    volume = validate_non_negative(volume_m3, "volume_m3")
    thresholds = config.ACCUMULATION_RISK_THRESHOLDS_M3

    required = ("low", "moderate", "high")
    if any(key not in thresholds for key in required):
        raise ValueError(
            "ACCUMULATION_RISK_THRESHOLDS_M3 must define low, moderate, and high"
        )

    low = validate_non_negative(thresholds["low"], "low accumulation threshold")
    moderate = validate_non_negative(
        thresholds["moderate"], "moderate accumulation threshold"
    )
    high = validate_non_negative(thresholds["high"], "high accumulation threshold")

    if not low <= moderate <= high:
        raise ValueError("Accumulation thresholds must be in increasing order")

    if volume >= high:
        return "high"
    if volume >= moderate:
        return "moderate"
    if volume >= low:
        return "low"
    return "minimal"


def calculate_water_balance_step(
    previous_storage_m3: float,
    runoff_m3_per_second: float,
    drainage_capacity_m3_per_second: float,
    timestep_seconds: float,
    additional_loss_rate_m3_per_second: float = 0.0,
) -> dict[str, float]:
    """Calculate one timestep, preventing drainage or losses from removing more water than exists."""
    previous_storage = validate_non_negative(
        previous_storage_m3, "previous_storage_m3"
    )
    runoff_rate = validate_non_negative(
        runoff_m3_per_second, "runoff_m3_per_second"
    )
    drainage_capacity = validate_non_negative(
        drainage_capacity_m3_per_second,
        "drainage_capacity_m3_per_second",
    )
    timestep = validate_non_negative(timestep_seconds, "timestep_seconds")
    if timestep == 0:
        raise ValueError("timestep_seconds must be greater than 0")

    configured_loss_rate = validate_non_negative(
        additional_loss_rate_m3_per_second,
        "additional_loss_rate_m3_per_second",
    )

    available_volume = previous_storage + runoff_rate * timestep

    # The drain can remove stored water as well as current runoff, but never
    # more than its capacity or the water available during this timestep.
    drainage_outflow = min(drainage_capacity, available_volume / timestep)
    volume_after_drainage = max(
        0.0,
        available_volume - drainage_outflow * timestep,
    )

    loss_volume = min(
        volume_after_drainage,
        configured_loss_rate * timestep,
    )
    actual_loss_rate = loss_volume / timestep
    ending_storage = max(0.0, volume_after_drainage - loss_volume)

    return {
        "drainage_outflow_m3_per_second": round(drainage_outflow, 6),
        "additional_loss_rate_m3_per_second": round(actual_loss_rate, 6),
        "change_in_storage_m3": round(ending_storage - previous_storage, 6),
        "estimated_accumulation_m3": round(ending_storage, 6),
    }


def _record_key(record: dict[str, Any], source: str) -> tuple[str, str]:
    """Return a normalized location-and-time key for joining input records."""
    location_id = record.get("location_id")
    if not isinstance(location_id, str) or not location_id.strip():
        raise ValueError(f"{source} record has no valid location_id")

    timestamp = normalize_timestamp(record.get("timestamp"))
    return location_id, timestamp


def build_water_accumulation_output(
    runoff_data: dict[str, Any],
    drainage_data: dict[str, Any],
) -> dict[str, Any]:
    """Join runoff and drainage data, then simulate storage by location and time."""
    runoff_records = runoff_data.get("records")
    drainage_records = drainage_data.get("records")

    if not isinstance(runoff_records, list):
        raise ValueError("runoff.json must contain a 'records' list")
    if not isinstance(drainage_records, list):
        raise ValueError("drainage.json must contain a 'records' list")

    timestep = validate_non_negative(
        config.SIMULATION_TIMESTEP_SECONDS,
        "SIMULATION_TIMESTEP_SECONDS",
    )
    if timestep == 0:
        raise ValueError("SIMULATION_TIMESTEP_SECONDS must be greater than 0")

    initial_storage = validate_non_negative(
        config.DEFAULT_INITIAL_STORAGE_M3,
        "DEFAULT_INITIAL_STORAGE_M3",
    )
    loss_rate = validate_non_negative(
        config.ADDITIONAL_LOSS_RATE_M3_PER_S,
        "ADDITIONAL_LOSS_RATE_M3_PER_S",
    )

    drainage_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for index, record in enumerate(drainage_records):
        if not isinstance(record, dict):
            raise ValueError(f"Drainage record {index} must be a JSON object")

        key = _record_key(record, "Drainage")
        if key in drainage_by_key:
            raise ValueError(f"Duplicate drainage record for {key!r}")
        drainage_by_key[key] = record

    grouped: dict[str, list[dict[str, Any]]] = {}
    seen_runoff_keys: set[tuple[str, str]] = set()

    for index, record in enumerate(runoff_records):
        if not isinstance(record, dict):
            raise ValueError(f"Runoff record {index} must be a JSON object")

        key = _record_key(record, "Runoff")
        if key in seen_runoff_keys:
            raise ValueError(f"Duplicate runoff record for {key!r}")
        seen_runoff_keys.add(key)

        location_id, timestamp = key
        grouped.setdefault(location_id, []).append(
            {
                "timestamp": timestamp,
                "sort_time": datetime.fromisoformat(timestamp),
                "runoff": record,
                "drainage": drainage_by_key.get(key),
            }
        )

    output_records: list[dict[str, Any]] = []
    status_counts: dict[str, int] = {}

    for location_id, entries in grouped.items():
        entries.sort(key=lambda item: item["sort_time"])
        previous_storage: float | None = None
        has_started = False
        previous_time: datetime | None = None

        for entry in entries:
            current_time = entry["sort_time"]

            if previous_time is not None:
                interval_seconds = (current_time - previous_time).total_seconds()
                if interval_seconds != timestep:
                    raise ValueError(
                        f"{location_id} records are {interval_seconds:g} seconds "
                        f"apart, but the configured timestep is {timestep:g} seconds. "
                        "Check for missing or irregular timestamps."
                    )
            previous_time = current_time

            if not has_started:
                previous_storage = initial_storage
                has_started = True

            runoff_record = entry["runoff"]
            drainage_record = entry["drainage"]
            runoff_rate = runoff_record.get("runoff_m3_per_second")

            drainage_capacity = (
                drainage_record.get("network_capacity_m3_per_second")
                if drainage_record is not None
                else None
            )

            status: str
            step: dict[str, float] | None = None

            if previous_storage is None:
                status = "unknown_prior_storage"
            elif runoff_rate is None:
                status = "missing_runoff"
            elif drainage_capacity is None:
                status = "missing_drainage_capacity"
            else:
                step = calculate_water_balance_step(
                    previous_storage_m3=previous_storage,
                    runoff_m3_per_second=runoff_rate,
                    drainage_capacity_m3_per_second=drainage_capacity,
                    timestep_seconds=timestep,
                    additional_loss_rate_m3_per_second=loss_rate,
                )
                status = "estimated"
                previous_storage = step["estimated_accumulation_m3"]

            if step is None:
                output_records.append(
                    {
                        "location_id": location_id,
                        "timestamp": entry["timestamp"],
                        "runoff_m3_per_second": runoff_rate,
                        "drainage_outflow_m3_per_second": None,
                        "previous_stored_water_m3": previous_storage,
                        "change_in_storage_m3": None,
                        "estimated_accumulation_m3": None,
                        "risk_category": None,
                        "status": status,
                        "data_status": "MISSING_INPUT",
                    }
                )
                # After a missing interval, later storage cannot be known from
                # this run because the water balance has a gap.
                previous_storage = None
            else:
                output_records.append(
                    {
                        "location_id": location_id,
                        "timestamp": entry["timestamp"],
                        "runoff_m3_per_second": runoff_rate,
                        "drainage_outflow_m3_per_second": (
                            step["drainage_outflow_m3_per_second"]
                        ),
                        "previous_stored_water_m3": round(
                            previous_storage
                            - step["change_in_storage_m3"],
                            6,
                        ),
                        "change_in_storage_m3": step["change_in_storage_m3"],
                        "estimated_accumulation_m3": (
                            step["estimated_accumulation_m3"]
                        ),
                        "additional_loss_rate_m3_per_second": (
                            step["additional_loss_rate_m3_per_second"]
                        ),
                        "risk_category": classify_accumulation(
                            step["estimated_accumulation_m3"]
                        ),
                        "status": status,
                        "data_status": config.DATA_TYPE_SIMULATED,
                        "data_type": runoff_record.get("data_type"),
                    }
                )

            status_counts[status] = status_counts.get(status, 0) + 1

    return {
        "metadata": {
            "module": "hydrology.simulation.water_accumulation",
            "formula": "change_in_storage = (runoff - drainage - losses) * timestep",
            "volume_units": "m^3",
            "flow_units": "m^3/second",
            "timestep_seconds": timestep,
            "initial_storage_m3": initial_storage,
            "additional_loss_rate_m3_per_second": loss_rate,
            "risk_threshold_note": (
                "Volume categories are configurable screening bands, not "
                "validated flood warnings."
            ),
            "depth_note": (
                "No flood depth is calculated. Volume cannot be converted to "
                "depth without a defensible inundated area and spatial method."
            ),
            "record_count": len(output_records),
            "status_counts": status_counts,
        },
        "records": output_records,
    }


def main() -> None:
    ensure_hydrology_dirs()
    runoff_data = load_json(config.RUNOFF_OUTPUT_PATH)
    drainage_data = load_json(config.DRAINAGE_OUTPUT_PATH)

    result = build_water_accumulation_output(runoff_data, drainage_data)
    save_json(result, config.WATER_ACCUMULATION_OUTPUT_PATH)

    print(f"Saved water accumulation output: {config.WATER_ACCUMULATION_OUTPUT_PATH}")
    print(f"Records: {result['metadata']['record_count']}")
    print(f"Statuses: {result['metadata']['status_counts']}")


if __name__ == "__main__":
    main()