"""Route estimated runoff through a clearly simulated drainage network."""

from __future__ import annotations

from typing import Any

from hydrology import config
from hydrology.simulation.runoff_calculator import normalize_timestamp
from hydrology.utils.hydrology_utils import (
    ensure_hydrology_dirs,
    load_json,
    save_json,
    validate_non_negative,
)


def build_simulated_network() -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    float,
    str,
]:
    """Build and validate the configured, simulated series network."""
    capacities = config.SIMULATED_DRAINAGE_CAPACITIES_M3_PER_S
    connections = config.SIMULATED_DRAINAGE_CONNECTIONS

    if not capacities:
        raise ValueError("No simulated drainage capacities are configured")

    components: list[dict[str, Any]] = []
    drainage_ids: dict[str, str] = {}

    for node_key, raw_capacity in capacities.items():
        capacity = validate_non_negative(
            raw_capacity,
            f"capacity for {node_key}",
        )
        drainage_id = f"SIM_{node_key.upper()}"
        drainage_ids[node_key] = drainage_id
        components.append(
            {
                "drainage_id": drainage_id,
                "node_key": node_key,
                "capacity_m3_per_second": capacity,
                "capacity_status": "SIMULATED_ASSUMPTION",
                "data_status": config.DRAINAGE_DATA_STATUS,
            }
        )

    if not isinstance(connections, (list, tuple)):
        raise ValueError("SIMULATED_DRAINAGE_CONNECTIONS must be a list or tuple")

    if len(connections) != len(components) - 1:
        raise ValueError(
            "This simplified model requires one connected series of components"
        )

    connection_records: list[dict[str, Any]] = []
    next_node: dict[str, str] = {}
    incoming_nodes: set[str] = set()

    for connection in connections:
        if not isinstance(connection, (list, tuple)) or len(connection) != 2:
            raise ValueError(f"Invalid simulated connection: {connection!r}")

        from_key, to_key = connection
        if from_key not in drainage_ids or to_key not in drainage_ids:
            raise ValueError(f"Connection refers to an unknown node: {connection!r}")
        if from_key == to_key or from_key in next_node or to_key in incoming_nodes:
            raise ValueError(f"Connections must form a single non-branching chain: {connection!r}")

        next_node[from_key] = to_key
        incoming_nodes.add(to_key)
        connection_records.append(
            {
                "from_node_id": drainage_ids[from_key],
                "to_node_id": drainage_ids[to_key],
                "data_status": config.DRAINAGE_DATA_STATUS,
            }
        )

    starts = [key for key in drainage_ids if key not in incoming_nodes]
    if len(starts) != 1:
        raise ValueError("The simulated network must have exactly one starting node")

    visited: set[str] = set()
    current = starts[0]
    while current not in visited:
        visited.add(current)
        if current not in next_node:
            break
        current = next_node[current]

    if len(visited) != len(drainage_ids):
        raise ValueError("Every simulated component must belong to the same series")

    bottleneck = min(
        components,
        key=lambda component: component["capacity_m3_per_second"],
    )
    return (
        components,
        connection_records,
        bottleneck["capacity_m3_per_second"],
        bottleneck["drainage_id"],
    )


def route_flow(
    runoff_m3_per_second: float | None,
    network_capacity_m3_per_second: float,
) -> tuple[float | None, str]:
    """Limit outflow to the simulated network capacity."""
    capacity = validate_non_negative(
        network_capacity_m3_per_second,
        "network_capacity_m3_per_second",
    )

    if runoff_m3_per_second is None:
        return None, "not_estimated_missing_runoff"

    runoff = validate_non_negative(runoff_m3_per_second, "runoff_m3_per_second")
    outflow = min(runoff, capacity)

    if runoff > capacity:
        return outflow, "capacity_exceeded"
    return outflow, "within_capacity"


def build_drainage_output(runoff_data: dict[str, Any]) -> dict[str, Any]:
    """Create the network description and per-timestamp drainage estimates."""
    components, connections, capacity, bottleneck_id = build_simulated_network()

    runoff_records = runoff_data.get("records")
    if not isinstance(runoff_records, list):
        raise ValueError("runoff.json must contain a 'records' list")

    records: list[dict[str, Any]] = []
    status_counts: dict[str, int] = {}

    for index, runoff_record in enumerate(runoff_records):
        if not isinstance(runoff_record, dict):
            raise ValueError(f"Runoff record {index} must be a JSON object")

        location_id = runoff_record.get("location_id")
        timestamp = runoff_record.get("timestamp")
        if not isinstance(location_id, str) or not location_id.strip():
            raise ValueError(f"Runoff record {index} has no valid location_id")

        local_timestamp = normalize_timestamp(timestamp)
        runoff_rate = runoff_record.get("runoff_m3_per_second")
        outflow, status = route_flow(runoff_rate, capacity)

        records.append(
            {
                "location_id": location_id,
                "timestamp": local_timestamp,
                "runoff_m3_per_second": runoff_rate,
                "drainage_outflow_m3_per_second": outflow,
                "network_capacity_m3_per_second": capacity,
                "bottleneck_drainage_id": bottleneck_id,
                "capacity_status": status,
                "data_status": config.DRAINAGE_DATA_STATUS,
            }
        )
        status_counts[status] = status_counts.get(status, 0) + 1

    return {
        "metadata": {
            "module": "hydrology.simulation.drainage_model",
            "model_type": "SIMULATED",
            "assumption": (
                "Configured components are assumed to connect in series. "
                "This is not real Vadodara municipal drainage infrastructure."
            ),
            "flow_units": "m^3/second",
            "record_count": len(records),
            "status_counts": status_counts,
        },
        "components": components,
        "connections": connections,
        "records": records,
    }


def main() -> None:
    ensure_hydrology_dirs()
    runoff_data = load_json(config.RUNOFF_OUTPUT_PATH)
    drainage_data = build_drainage_output(runoff_data)
    save_json(drainage_data, config.DRAINAGE_OUTPUT_PATH)

    print(f"Saved drainage output: {config.DRAINAGE_OUTPUT_PATH}")
    print(f"Records: {drainage_data['metadata']['record_count']}")
    print(f"Statuses: {drainage_data['metadata']['status_counts']}")


if __name__ == "__main__":
    main()