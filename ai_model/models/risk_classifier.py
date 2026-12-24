import math
from typing import Any

try:
    from .. import config
except ImportError:
    import config


def _valid_nonnegative_number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None

    number = float(value)
    if not math.isfinite(number) or number < 0:
        return None

    return number


def _score_from_bands(
    value: float | None,
    bands: tuple[tuple[float, int], ...],
) -> int:
    if value is None:
        return 0

    score = 0
    for threshold, band_score in bands:
        if value >= threshold:
            score = band_score
        else:
            break

    return score


def _score_from_thresholds(
    value: float | None,
    thresholds: tuple[float, ...],
    scores: tuple[int, ...],
) -> int:
    if value is None:
        return 0

    if len(thresholds) != len(scores):
        raise ValueError("Each scoring threshold must have a matching score.")

    score = 0
    for threshold, band_score in zip(thresholds, scores):
        if value >= threshold:
            score = band_score
        else:
            break

    return score


def _category_for_score(score: int) -> str:
    category = "LOW"
    for threshold, name in config.RISK_CATEGORY_THRESHOLDS:
        if score >= threshold:
            category = name
        else:
            break
    return category


def classify_risk(feature: dict[str, Any]) -> dict[str, Any]:
    """Return a transparent heuristic score and its contributing factors."""
    factors: list[dict[str, Any]] = []

    intensity = _valid_nonnegative_number(
        feature.get("rainfall_intensity_mm_per_hour")
    )
    rainfall_points = _score_from_bands(
        intensity,
        config.RAINFALL_INTENSITY_BANDS_MM_PER_HOUR,
    )
    factors.append(
        {
            "factor": "rainfall_intensity_mm_per_hour",
            "value": intensity,
            "points": rainfall_points,
        }
    )

    elevation = _valid_nonnegative_number(feature.get("elevation_m"))
    areas = feature.get("flood_prone_areas")
    has_area = isinstance(areas, list) and bool(areas)
    low_lying_points = (
        config.LOW_LYING_AREA_SCORE if has_area else 0
    )
    factors.append(
        {
            "factor": "potential_low_lying_area",
            "value": has_area,
            "points": low_lying_points,
            "elevation_m": elevation,
        }
    )

    runoff = _valid_nonnegative_number(feature.get("runoff_m3_per_second"))
    drainage_outflow = _valid_nonnegative_number(
        feature.get("drainage_outflow_m3_per_second")
    )

    runoff_used = runoff
    if runoff is not None and drainage_outflow is not None:
        runoff_used = max(runoff - drainage_outflow, 0.0)

    runoff_points = _score_from_thresholds(
        runoff_used,
        config.RUNOFF_THRESHOLDS_M3_PER_SECOND,
        config.RUNOFF_SCORES,
    )
    factors.append(
        {
            "factor": "runoff_after_drainage_m3_per_second",
            "value": runoff_used,
            "runoff_m3_per_second": runoff,
            "drainage_outflow_m3_per_second": drainage_outflow,
            "points": runoff_points,
        }
    )

    accumulation = _valid_nonnegative_number(
        feature.get("estimated_accumulation_m3")
    )
    accumulation_points = _score_from_thresholds(
        accumulation,
        config.ACCUMULATION_THRESHOLDS_M3,
        config.ACCUMULATION_SCORES,
    )
    factors.append(
        {
            "factor": "estimated_accumulation_m3",
            "value": accumulation,
            "points": accumulation_points,
        }
    )

    raw_score = (
        rainfall_points
        + low_lying_points
        + runoff_points
        + accumulation_points
    )
    score = min(max(int(raw_score), 0), config.MAX_RISK_SCORE)

    required_values = (
        intensity,
        elevation,
        runoff,
        drainage_outflow,
        accumulation,
    )
    data_quality = (
        "complete"
        if all(value is not None for value in required_values)
        else "incomplete"
    )

    return {
        "risk_score": score,
        "risk_category": _category_for_score(score),
        "contributing_factors": factors,
        "data_quality": data_quality,
    }