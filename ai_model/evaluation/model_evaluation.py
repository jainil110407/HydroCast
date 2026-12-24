from typing import Any

try:
    from .. import config
except ImportError:
    import config


def summarize_predictions(response: dict[str, Any]) -> dict[str, Any]:
    """Summarize prediction outputs without claiming predictive performance."""
    predictions = response.get("predictions")
    if not isinstance(predictions, list):
        raise ValueError("Response must contain a predictions list.")

    categories = [name for _, name in config.RISK_CATEGORY_THRESHOLDS]
    category_counts = {category: 0 for category in categories}
    category_counts["UNKNOWN"] = 0

    data_quality_counts = {
        "complete": 0,
        "incomplete": 0,
        "UNKNOWN": 0,
    }

    for index, prediction in enumerate(predictions):
        if not isinstance(prediction, dict):
            raise ValueError(f"Prediction at index {index} must be an object.")

        category = prediction.get("risk_category")
        if category in category_counts and category != "UNKNOWN":
            category_counts[category] += 1
        else:
            category_counts["UNKNOWN"] += 1

        quality = prediction.get("data_quality")
        if quality in ("complete", "incomplete"):
            data_quality_counts[quality] += 1
        else:
            data_quality_counts["UNKNOWN"] += 1

    return {
        "evaluation_type": "descriptive_summary",
        "sample_count": len(predictions),
        "risk_category_counts": category_counts,
        "data_quality_counts": data_quality_counts,
        "performance_metrics": None,
        "performance_metrics_reason": (
            "No historical labeled flood events are available; "
            "accuracy, precision, recall, and similar metrics cannot be computed."
        ),
    }