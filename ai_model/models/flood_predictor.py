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


def predict(inputs: dict[str, Any]) -> dict[str, Any]:
    """Build the backend-compatible flood-risk response from loaded inputs."""
    engineered = build_features(inputs)
    predictions: list[dict[str, Any]] = []

    for feature in engineered["features"]:
        areas = feature.get("flood_prone_areas")
        if isinstance(areas, list) and areas:
            for area in areas:
                predictions.append(_make_prediction(feature, area, inputs))
        else:
            predictions.append(_make_prediction(feature, None, inputs))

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
            "Rule-based screening predictions are available, but some inputs are "
            "missing. Results are not verified flood detections or flood-depth "
            "estimates."
        )
    else:
        status = "available"
        model_status = "ready"
        message = (
            "Rule-based screening predictions are available. Results are not "
            "verified flood detections or flood-depth estimates."
        )

    return {
        "status": status,
        "model_status": model_status,
        "prediction_method": config.PREDICTION_METHOD,
        "predictions": predictions,
        "message": message,
    }