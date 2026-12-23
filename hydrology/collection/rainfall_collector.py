"""
Step 4: Collect hourly rainfall data from Open-Meteo for the HydroCast
study area (Sayajigunj-Alkapuri-Akota, Vadodara).

Outputs:
- Raw API response (gitignored): hydrology/data/raw/open_meteo_*.json
- Processed contract JSON      : hydrology/outputs/rainfall.json

Usage (from HydroCast/ root):
    python -m hydrology.collection.rainfall_collector
    python -m hydrology.collection.rainfall_collector --mode historical --start 2025-07-01 --end 2025-07-03
"""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import requests

from hydrology import config
from hydrology.utils.hydrology_utils import (
    classify_rainfall,
    convert_iso_to_timezone,
    ensure_hydrology_dirs,
    get_local_now_iso,
    precipitation_mm_to_intensity_mm_per_hour,
    save_json,
    validate_non_negative,
)


def fetch_json_with_retries(url: str, params: dict[str, Any]) -> dict[str, Any]:
    """
    Perform an HTTP GET request and return parsed JSON.

    Handles timeouts, HTTP 429 rate limits, temporary 5xx server errors,
    network failures, and non-JSON responses safely.
    """
    last_error: Exception | None = None

    for attempt in range(1, config.MAX_RETRY_ATTEMPTS + 1):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=config.REQUEST_TIMEOUT_SECONDS,
            )

            # Handle rate limit (HTTP 429) with Retry-After or backoff
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                wait_s = (
                    float(retry_after)
                    if retry_after and retry_after.isdigit()
                    else config.RETRY_BACKOFF_SECONDS * attempt
                )
                print(f"[WARN] Rate limited (429). Waiting {wait_s:.0f}s (attempt {attempt}/{config.MAX_RETRY_ATTEMPTS})...")
                last_error = RuntimeError(f"HTTP 429 rate limit from {url}")
                if attempt < config.MAX_RETRY_ATTEMPTS:
                    time.sleep(wait_s)
                    continue
                raise last_error

            # Retry temporary server errors (500, 502, 503, 504)
            if 500 <= response.status_code < 600:
                wait_s = config.RETRY_BACKOFF_SECONDS * attempt
                print(f"[WARN] Server error HTTP {response.status_code}. Retrying in {wait_s}s...")
                last_error = RuntimeError(f"HTTP {response.status_code} from {url}")
                if attempt < config.MAX_RETRY_ATTEMPTS:
                    time.sleep(wait_s)
                    continue
                raise last_error

            # Fail immediately on other client errors (e.g., 400 Bad Request)
            response.raise_for_status()

            try:
                payload = response.json()
            except ValueError as exc:
                raise ValueError(f"API did not return valid JSON: {exc}") from exc

            if not isinstance(payload, dict):
                raise ValueError("Expected top-level JSON object from Open-Meteo API")

            return payload

        except requests.Timeout as exc:
            last_error = exc
            print(f"[WARN] Request timed out (attempt {attempt}/{config.MAX_RETRY_ATTEMPTS}).")
        except requests.RequestException as exc:
            last_error = exc
            print(f"[WARN] Network/API error (attempt {attempt}/{config.MAX_RETRY_ATTEMPTS}): {exc}")

        if attempt < config.MAX_RETRY_ATTEMPTS:
            time.sleep(config.RETRY_BACKOFF_SECONDS * attempt)

    raise RuntimeError(f"Failed to fetch rainfall data after {config.MAX_RETRY_ATTEMPTS} attempts: {last_error}")


def parse_open_meteo_hourly(
    raw_payload: dict[str, Any],
    location_id: str,
    retrieved_at_local: str,
    mode: str,
) -> dict[str, Any]:
    """
    Validate and convert an Open-Meteo hourly response into HydroCast's
    rainfall.json contract with Asia/Kolkata timestamps.
    """
    hourly = raw_payload.get("hourly")
    if not isinstance(hourly, dict):
        raise ValueError("Open-Meteo response is missing 'hourly' object")

    times = hourly.get("time")
    precip_values = hourly.get("precipitation")

    if not isinstance(times, list) or not isinstance(precip_values, list):
        raise ValueError("Open-Meteo 'hourly.time' and 'hourly.precipitation' must be lists")

    if len(times) == 0:
        raise ValueError("Open-Meteo returned zero hourly records")

    if len(times) != len(precip_values):
        raise ValueError(
            f"Mismatched hourly array lengths: time={len(times)}, precipitation={len(precip_values)}"
        )

    # Open-Meteo snaps coordinates to the nearest weather-model grid cell
    api_lat = raw_payload.get("latitude", config.STUDY_AREA_LATITUDE)
    api_lon = raw_payload.get("longitude", config.STUDY_AREA_LONGITUDE)
    local_tz = ZoneInfo(config.LOCAL_TIMEZONE)
    retrieved_dt = datetime.fromisoformat(retrieved_at_local)

    interval_hours = 1.0
    records: list[dict[str, Any]] = []
    missing_count = 0
    counts_by_type: dict[str, int] = {}

    for raw_time, raw_precip in zip(times, precip_values):
        # Request uses timezone="UTC", so naive strings from Open-Meteo are UTC
        local_ts = convert_iso_to_timezone(
            str(raw_time),
            target_tz_name=config.LOCAL_TIMEZONE,
            assume_source_tz_name=config.UTC_TIMEZONE,
        )
        record_dt = datetime.fromisoformat(local_ts).astimezone(local_tz)

        # Validate precipitation honestly: preserve None as JSON null
        if raw_precip is None:
            precip_mm = None
            missing_count += 1
        else:
            precip_mm = round(validate_non_negative(raw_precip, "precipitation"), 4)

        avg_intensity = precipitation_mm_to_intensity_mm_per_hour(precip_mm, interval_hours)
        rain_category = classify_rainfall(avg_intensity)

        # Distinguish HISTORICAL (model past) vs FORECAST (model future).
        # Never label Open-Meteo model data as OBSERVED rain-gauge measurements!
        if mode == "historical":
            data_type = config.DATA_TYPE_HISTORICAL
        else:
            data_type = (
                config.DATA_TYPE_FORECAST
                if record_dt > retrieved_dt
                else config.DATA_TYPE_HISTORICAL
            )

        counts_by_type[data_type] = counts_by_type.get(data_type, 0) + 1

        records.append({
            "location_id": location_id,
            "latitude": float(api_lat),
            "longitude": float(api_lon),
            "timestamp": local_ts,
            "precipitation_mm": precip_mm,
            "interval_hours": interval_hours,
            "rainfall_intensity_mm_per_hour": avg_intensity,
            "rainfall_category": rain_category,
            "data_type": data_type,
            "source": config.OPEN_METEO_SOURCE_NAME,
            "retrieved_at": retrieved_at_local,
        })

    return {
        "metadata": {
            "module": "hydrology.rainfall_collector",
            "study_area": config.STUDY_AREA_NAME,
            "location_id": location_id,
            "requested_latitude": config.STUDY_AREA_LATITUDE,
            "requested_longitude": config.STUDY_AREA_LONGITUDE,
            "model_grid_latitude": float(api_lat),
            "model_grid_longitude": float(api_lon),
            "source": config.OPEN_METEO_SOURCE_NAME,
            "collection_mode": mode,
            "timezone": config.LOCAL_TIMEZONE,
            "retrieved_at": retrieved_at_local,
            "record_count": len(records),
            "missing_precipitation_count": missing_count,
            "counts_by_data_type": counts_by_type,
            "temporal_note": (
                "precipitation_mm is accumulated depth over the preceding 1-hour interval. "
                "rainfall_intensity_mm_per_hour is the interval AVERAGE (precipitation_mm / 1.0 hr), "
                "not an instantaneous peak intensity."
            ),
            "data_type_note": (
                "Open-Meteo provides weather-model forecast and historical reanalysis values, "
                "not physical ground rain-gauge OBSERVED readings."
            ),
        },
        "records": records,
    }


def collect_rainfall(
    mode: str = "forecast",
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """Fetch raw Open-Meteo rainfall data, archive it, and export rainfall.json."""
    ensure_hydrology_dirs()
    retrieved_at_local = get_local_now_iso()

    if mode == "forecast":
        url = config.OPEN_METEO_FORECAST_URL
        params = {
            "latitude": config.STUDY_AREA_LATITUDE,
            "longitude": config.STUDY_AREA_LONGITUDE,
            "hourly": "precipitation",
            "past_hours": config.PAST_HOURS_TO_INCLUDE,
            "forecast_hours": config.FORECAST_HOURS_AHEAD,
            "timezone": config.UTC_TIMEZONE,
        }
        raw_filename = f"open_meteo_forecast_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    elif mode == "historical":
        if not start_date or not end_date:
            raise ValueError("Historical mode requires both --start YYYY-MM-DD and --end YYYY-MM-DD")
        # Validate date strings early before hitting the API
        datetime.strptime(start_date, "%Y-%m-%d")
        datetime.strptime(end_date, "%Y-%m-%d")
        url = config.OPEN_METEO_ARCHIVE_URL
        params = {
            "latitude": config.STUDY_AREA_LATITUDE,
            "longitude": config.STUDY_AREA_LONGITUDE,
            "hourly": "precipitation",
            "start_date": start_date,
            "end_date": end_date,
            "timezone": config.UTC_TIMEZONE,
        }
        raw_filename = f"open_meteo_archive_{start_date}_to_{end_date}.json"
    else:
        raise ValueError(f"Unsupported mode: {mode!r}. Use 'forecast' or 'historical'.")

    print(f"[INFO] Requesting {mode} rainfall from Open-Meteo for ({config.STUDY_AREA_LATITUDE}, {config.STUDY_AREA_LONGITUDE})...")
    raw_payload = fetch_json_with_retries(url, params)

    # Save raw API response (gitignored) for auditability
    raw_path = config.DATA_RAW_DIR / raw_filename
    save_json(raw_payload, raw_path)
    print(f"[INFO] Saved raw API payload  : {raw_path}")

    # Parse, convert timezone to Asia/Kolkata, and validate
    rainfall_data = parse_open_meteo_hourly(
        raw_payload=raw_payload,
        location_id=config.DEFAULT_LOCATION_ID,
        retrieved_at_local=retrieved_at_local,
        mode=mode,
    )

    save_json(rainfall_data, config.RAINFALL_OUTPUT_PATH)
    meta = rainfall_data["metadata"]
    print(f"[INFO] Saved rainfall output  : {config.RAINFALL_OUTPUT_PATH}")
    print(
        f"[INFO] Records={meta['record_count']} | Missing={meta['missing_precipitation_count']} | "
        f"Types={meta['counts_by_data_type']}"
    )
    print(
        f"[INFO] First timestamp (IST)  : {rainfall_data['records'][0]['timestamp']}"
    )
    print(
        f"[INFO] Last timestamp  (IST)  : {rainfall_data['records'][-1]['timestamp']}"
    )
    return rainfall_data


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Collect hourly rainfall data from Open-Meteo for HydroCast."
    )
    parser.add_argument(
        "--mode",
        choices=["forecast", "historical"],
        default="forecast",
        help="Use 'forecast' (past+next hours) or 'historical' (archive date range).",
    )
    parser.add_argument("--start", help="Start date YYYY-MM-DD (required for historical mode).")
    parser.add_argument("--end", help="End date YYYY-MM-DD (required for historical mode).")
    args = parser.parse_args()

    collect_rainfall(mode=args.mode, start_date=args.start, end_date=args.end)


if __name__ == "__main__":
    main()