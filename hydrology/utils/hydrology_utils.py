"""
Shared utility functions for HydroCast Hydrology Module (Member 2).

Handles:
- Directory creation and strict JSON reading/writing
- Timezone-safe ISO-8601 timestamp formatting and conversion (Asia/Kolkata)
- Conversion between accumulated precipitation (mm) and average intensity (mm/hr)
- Qualitative rainfall classification and basic input validation
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from hydrology import config


# ---------------------------------------------------------------------------
# 1. File & JSON Helpers
# ---------------------------------------------------------------------------
def ensure_hydrology_dirs() -> None:
    """Create raw, processed, and outputs folders if they do not exist."""
    for folder in (config.DATA_RAW_DIR, config.DATA_PROCESSED_DIR, config.OUTPUTS_DIR):
        folder.mkdir(parents=True, exist_ok=True)


def save_json(data: Any, path: Path) -> None:
    """
    Save Python data to a formatted UTF-8 JSON file.

    allow_nan=False guarantees strict JSON compliance (no NaN/Infinity tokens,
    which break JavaScript/frontend JSON parsers).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)


def load_json(path: Path) -> Any:
    """Load and return JSON data from disk, raising a clear error if missing."""
    if not path.exists():
        raise FileNotFoundError(f"Required JSON file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 2. Timestamp & Timezone Helpers
# ---------------------------------------------------------------------------
def get_utc_now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string (e.g., 2026-07-15T08:00:00+00:00)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_local_now_iso(tz_name: str = config.LOCAL_TIMEZONE) -> str:
    """Return the current local time in the configured timezone (default: Asia/Kolkata)."""
    return datetime.now(ZoneInfo(tz_name)).isoformat(timespec="seconds")


def convert_iso_to_timezone(
    timestamp_str: str,
    target_tz_name: str = config.LOCAL_TIMEZONE,
    assume_source_tz_name: str = config.UTC_TIMEZONE,
) -> str:
    """
    Parse an ISO-8601 timestamp string and convert it to target_tz_name.

    - Handles trailing 'Z' (UTC) for compatibility across Python 3.10+.
    - If the input string has no timezone offset (naive), it is assumed to be in
      assume_source_tz_name before conversion.
    - Raises ValueError on empty or invalid timestamp strings.
    """
    if not isinstance(timestamp_str, str) or not timestamp_str.strip():
        raise ValueError(f"Invalid empty or non-string timestamp: {timestamp_str!r}")

    cleaned = timestamp_str.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"

    try:
        dt = datetime.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(f"Could not parse ISO timestamp {timestamp_str!r}") from exc

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo(assume_source_tz_name))

    return dt.astimezone(ZoneInfo(target_tz_name)).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# 3. Physical Validation & Rainfall Conversions
# ---------------------------------------------------------------------------
def validate_non_negative(value: float | int, field_name: str) -> float:
    """
    Ensure a physical quantity is a finite number >= 0.
    Raises ValueError for NaN, Infinity, booleans, or negative values.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a number, got {type(value).__name__}")
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"{field_name} must be finite, got {value!r}")
    if num < 0.0:
        raise ValueError(f"{field_name} cannot be negative, got {num}")
    return num


def precipitation_mm_to_intensity_mm_per_hour(
    precipitation_mm: float | None,
    interval_hours: float = 1.0,
) -> float | None:
    """
    Convert accumulated precipitation depth (mm) over interval_hours into
    average rainfall intensity (mm/hr):

        I_avg = precipitation_mm / interval_hours

    Returns None if precipitation_mm is None (preserves missing data honestly).
    NOTE: This gives the interval-AVERAGE intensity, not an instantaneous peak.
    """
    if precipitation_mm is None:
        return None

    depth = validate_non_negative(precipitation_mm, "precipitation_mm")
    duration = validate_non_negative(interval_hours, "interval_hours")
    if duration == 0.0:
        raise ValueError("interval_hours must be greater than 0")

    return round(depth / duration, 4)


def classify_rainfall(intensity_mm_per_hour: float | None) -> str:
    """
    Return a qualitative rainfall category using config.RAINFALL_THRESHOLDS_MM_PER_HOUR.
    Returns 'missing' when intensity is None.
    """
    if intensity_mm_per_hour is None:
        return "missing"

    intensity = validate_non_negative(intensity_mm_per_hour, "intensity_mm_per_hour")
    t = config.RAINFALL_THRESHOLDS_MM_PER_HOUR

    if intensity == t["none"]:
        return "none"
    if intensity < t["light"]:
        return "light"
    if intensity < t["moderate"]:
        return "moderate"
    if intensity < t["heavy"]:
        return "heavy"
    if intensity < t["very_heavy"]:
        return "very_heavy"
    return "extremely_heavy"


# ---------------------------------------------------------------------------
# 4. Self-Test (run: python -m hydrology.utils.hydrology_utils)
# ---------------------------------------------------------------------------
def _run_self_test() -> None:
    print("=== hydrology_utils.py Self-Test ===")

    # 1. Timezone conversion: UTC -> IST (+05:30)
    ist = convert_iso_to_timezone("2026-07-15T08:00:00Z")
    print(f"UTC 08:00Z -> IST       : {ist}")
    assert ist == "2026-07-15T13:30:00+05:30"

    # 2. Naive Open-Meteo timestamp assumed UTC -> IST
    ist_naive = convert_iso_to_timezone("2026-07-15T08:00", assume_source_tz_name="UTC")
    assert ist_naive == "2026-07-15T13:30:00+05:30"

    # 3. Accumulated rainfall -> average intensity
    i_1h = precipitation_mm_to_intensity_mm_per_hour(10.0, interval_hours=1.0)
    i_30m = precipitation_mm_to_intensity_mm_per_hour(10.0, interval_hours=0.5)
    i_missing = precipitation_mm_to_intensity_mm_per_hour(None, interval_hours=1.0)
    print(f"10 mm in 1.0 hr         : {i_1h} mm/hr ({classify_rainfall(i_1h)})")
    print(f"10 mm in 0.5 hr         : {i_30m} mm/hr ({classify_rainfall(i_30m)})")
    print(f"Missing rain (None)     : {i_missing} ({classify_rainfall(i_missing)})")
    assert i_1h == 10.0
    assert i_30m == 20.0
    assert i_missing is None

    # 4. Verify invalid inputs raise ValueError
    for label, fn in [
        ("negative rain", lambda: precipitation_mm_to_intensity_mm_per_hour(-2.0)),
        ("zero interval", lambda: precipitation_mm_to_intensity_mm_per_hour(5.0, 0.0)),
        ("bad timestamp", lambda: convert_iso_to_timezone("not-a-date")),
    ]:
        try:
            fn()
            raise AssertionError(f"Expected ValueError for {label}")
        except ValueError:
            print(f"[PASS] Rejected {label}")

    print("[ALL SELF-TESTS PASSED]")


if __name__ == "__main__":
    _run_self_test()