from typing import Any

try:
    from .. import config
    from ..preprocessing.feature_engineering import build_features
    from .risk_classifier import classify_risk
except ImportError:
    import config
    from preprocessing.feature_engineering import build_features
    from risk_classifier import classify_risk


def _source_data_types(
    feature: dict[str, Any],
    inputs: dict[str, Any],
) -> list[str]:
    source_types: set[str] = set()

    rainfall_type = feature.get("rainfall_data_type")
    if isinstance(rainfall_type, str) and rainfall_type:
        source_types.add(rainfall_type)

    if inputs.get("elevation_features"):
        source_types.add("GIS_ELEVATION_DSM")
    if inputs.get("flood_prone_areas"):
        source_types.add("GIS_FLOOD_PRONE_AREAS")
    if feature.get("runoff_m3_per_second") is not None:
        source_types.add("RUNOFF_DATA")
    if feature.get("drainage_outflow_m3_per_second") is not None:
        source_types.add("DRAINAGE_OUTFLOW_DATA")
    if feature.get("estimated_accumulation_m3") is not None:
        source_types.add("WATER_ACCUMULATION_DATA")

    return sorted(source_types)


def _make_prediction(
    feature: dict[str, Any],
    area: dict[str, Any] | None,
    inputs: dict[str, Any],
) -> dict[str, Any]:
    classification = classify_risk(feature)

    return {
        "location_id": feature.get("location_id"),
        "cell_id": feature.get("cell_id"),
        "area_id": area.get("area_id") if area else None,
        "timestamp": feature.get("timestamp"),
        "prediction_method": config.PREDICTION_METHOD,
        "risk_score": classification["risk_score"],
        "risk_category": classification["risk_category"],
        "contributing_factors": classification["contributing_factors"],
        "data_quality": classification["data_quality"],
        "source_data_types": _source_data_types(feature, inputs),
    }


def _select_latest_features(features: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only features from the latest ISO timestamp (if timestamps exist)."""
    timestamps = [
        f.get("timestamp")
        for f in features
        if isinstance(f.get("timestamp"), str) and f.get("timestamp")
    ]
    if not timestamps:
        return features

    latest_ts = max(timestamps)
    return [f for f in features if f.get("timestamp") == latest_ts]


def predict(inputs: dict[str, Any]) -> dict[str, Any]:
    """Build a compact, backend-compatible flood-risk response (1 row per area_id)."""
    engineered = build_features(inputs)
    latest_features = _select_latest_features(engineered["features"])

    by_area: dict[str, dict[str, Any]] = {}
    fallback_prediction: dict[str, Any] | None = None

    for feature in latest_features:
        areas = feature.get("flood_prone_areas")
        if isinstance(areas, list) and areas:
            for area in areas:
                area_id = area.get("area_id")
                if not area_id:
                    continue
                candidate = _make_prediction(feature, area, inputs)
                existing = by_area.get(area_id)
                if existing is None or candidate["risk_score"] > existing["risk_score"]:
                    by_area[area_id] = candidate
        else:
            candidate = _make_prediction(feature, None, inputs)
            if (
                fallback_prediction is None
                or candidate["risk_score"] > fallback_prediction["risk_score"]
            ):
                fallback_prediction = candidate

    if by_area:
        predictions = [by_area[area_id] for area_id in sorted(by_area)]
    elif fallback_prediction is not None:
        predictions = [fallback_prediction]
    else:
        predictions = []

    if not predictions:
        status = "unavailable"
        model_status = "pending"
        message = "No predictions could be generated from the available inputs."
    elif any(
        prediction["data_quality"] == "incomplete"
        for prediction in predictions
    ):
        status = "partial"
        model_status = "ready"
        message = (
            "Rule-based screening predictions are available for the latest "
            "timestamp (one summary per flagged low-lying area), but some "
            "hydrology inputs are missing. Results are not verified flood "
            "detections or flood-depth estimates."
        )
    else:
        status = "available"
        model_status = "ready"
        message = (
            "Rule-based screening predictions are available for the latest "
            "timestamp (one summary per flagged low-lying area). Results are "
            "not verified flood detections or flood-depth estimates."
        )

    return {
        "status": status,
        "model_status": model_status,
        "prediction_method": config.PREDICTION_METHOD,
        "predictions": predictions,
        "message": message,
    }