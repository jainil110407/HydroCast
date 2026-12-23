"""
Central configuration for HydroCast Hydrology Module (Member 2).

Every script in hydrology/ imports paths, study-area coordinates, API settings,
physical constants, assumptions, and thresholds from this single file.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Folder & File Paths (resolved relative to HydroCast/hydrology/)
# ---------------------------------------------------------------------------
HYDROLOGY_DIR = Path(__file__).resolve().parent
REPO_ROOT = HYDROLOGY_DIR.parent

# Read-only reference paths from Member 1 (GIS)
GIS_OUTPUTS_DIR = REPO_ROOT / "gis" / "outputs"
GIS_ELEVATION_GEOJSON = GIS_OUTPUTS_DIR / "elevation.geojson"
GIS_FLOOD_AREAS_GEOJSON = GIS_OUTPUTS_DIR / "flood_prone_areas.geojson"

# Member 2 data & output folders
DATA_RAW_DIR = HYDROLOGY_DIR / "data" / "raw"
DATA_PROCESSED_DIR = HYDROLOGY_DIR / "data" / "processed"
OUTPUTS_DIR = HYDROLOGY_DIR / "outputs"

# Required JSON output contracts
RAINFALL_OUTPUT_PATH = OUTPUTS_DIR / "rainfall.json"
RUNOFF_OUTPUT_PATH = OUTPUTS_DIR / "runoff.json"
DRAINAGE_OUTPUT_PATH = OUTPUTS_DIR / "drainage.json"
WATER_ACCUMULATION_OUTPUT_PATH = OUTPUTS_DIR / "water_accumulation.json"

# ---------------------------------------------------------------------------
# 2. Study Area & Shared IDs (aligned with Member 1's gis/scripts/config.py)
#    DEMO_BBOX format: (west_lon, south_lat, east_lon, north_lat) in EPSG:4326
# ---------------------------------------------------------------------------
STUDY_AREA_NAME = "Sayajigunj-Alkapuri-Akota, Vadodara, Gujarat, India"
DEMO_BBOX = (73.1650, 22.2900, 73.1900, 22.3150)

# Midpoint of Member 1's DEMO_BBOX (used for point-based weather API queries)
STUDY_AREA_LATITUDE = round((DEMO_BBOX[1] + DEMO_BBOX[3]) / 2.0, 4)   # 22.3025
STUDY_AREA_LONGITUDE = round((DEMO_BBOX[0] + DEMO_BBOX[2]) / 2.0, 4)  # 73.1775

# Proposed shared location_id for study-area-wide weather queries.
# Confirm with Members 1, 3, 4, and 5 before locking in a final contract!
DEFAULT_LOCATION_ID = "VAD_ASA_DEMO"

# ---------------------------------------------------------------------------
# 3. Data Status Labels (never mix real observations with assumptions)
# ---------------------------------------------------------------------------
DATA_TYPE_OBSERVED = "OBSERVED"
DATA_TYPE_HISTORICAL = "HISTORICAL"
DATA_TYPE_FORECAST = "FORECAST"
DATA_TYPE_SIMULATED = "SIMULATED"

# ---------------------------------------------------------------------------
# 4. Timezone & Open-Meteo Rainfall API Settings
# ---------------------------------------------------------------------------
LOCAL_TIMEZONE = "Asia/Kolkata"
UTC_TIMEZONE = "UTC"

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
OPEN_METEO_SOURCE_NAME = "Open-Meteo API"

# How many hours ahead / behind to request from the forecast endpoint
FORECAST_HOURS_AHEAD = 24
PAST_HOURS_TO_INCLUDE = 24

# HTTP request safety settings
REQUEST_TIMEOUT_SECONDS = 20
MAX_RETRY_ATTEMPTS = 3
RETRY_BACKOFF_SECONDS = 2

# ---------------------------------------------------------------------------
# 5. Rainfall Classification Thresholds (mm accumulated in 1 hour)
#    Used only for qualitative labels / sanity checks.
# ---------------------------------------------------------------------------
RAINFALL_THRESHOLDS_MM_PER_HOUR = {
    "none": 0.0,
    "light": 2.5,
    "moderate": 7.6,
    "heavy": 35.5,
    "very_heavy": 64.5,
}

# ---------------------------------------------------------------------------
# 6. Catchment Area References (in km^2)
#    IMPORTANT: Member 1 has NOT yet provided true catchment boundaries/areas.
#    Do NOT fabricate a measured catchment area! Keep None until supplied.
# ---------------------------------------------------------------------------
# Reference only: 8,091 DEM cells * 900 m^2 (~30 m x 30 m) from elevation.geojson.
# This is the study grid area, NOT a delineated hydrological watershed.
STUDY_GRID_REFERENCE_AREA_KM2 = 7.282

# Replace None values only after Member 1 delivers validated catchment polygons.
CATCHMENT_AREAS_KM2: dict[str, float | None] = {
    DEFAULT_LOCATION_ID: None,
}

# ---------------------------------------------------------------------------
# 7. Runoff Calculation Settings — Rational Method: Q = 0.278 * C * I * A
#    Where Q = m^3/s, C = dimensionless runoff coefficient,
#          I = rainfall intensity (mm/hr), A = catchment area (km^2).
# ---------------------------------------------------------------------------
RATIONAL_METHOD_CONSTANT = 0.278

# Standard textbook literature ranges (configurable assumptions; NOT field-measured).
# Typical urban values are high (0.70-0.95) due to roofs, roads, and concrete.
RUNOFF_COEFFICIENTS = {
    "dense_urban_commercial": 0.85,   # e.g., Sayajigunj/Alkapuri built-up core
    "urban_residential_mixed": 0.70,  # mixed paved & residential streets
    "parks_open_soil": 0.25,          # permeable green spaces
}

# Default land-use assumption for the corridor until GIS land-cover data is added
DEFAULT_LAND_USE = "urban_residential_mixed"
DEFAULT_RUNOFF_COEFFICIENT = RUNOFF_COEFFICIENTS[DEFAULT_LAND_USE]

# ---------------------------------------------------------------------------
# 8. Drainage Network Assumptions (CLEARLY SIMULATED — NOT real Vadodara pipes)
#    Actual municipal stormwater pipe capacities are unavailable in this repo.
# ---------------------------------------------------------------------------
DRAINAGE_DATA_STATUS = DATA_TYPE_SIMULATED

# Placeholder node capacities (m^3/s) for conceptual network modelling
SIMULATED_DRAINAGE_CAPACITIES_M3_PER_S = {
    "inlet_node": 2.5,
    "collector_pipe": 5.0,
    "main_trunk_outfall": 8.0,
}

# ---------------------------------------------------------------------------
# 9. Water Accumulation Simulation Settings
#    Water balance: delta_V = (Q_in - Q_out) * delta_t
# ---------------------------------------------------------------------------
SIMULATION_TIMESTEP_SECONDS = 3600  # 1 hour (matches hourly rainfall interval)
DEFAULT_INITIAL_STORAGE_M3 = 0.0

# Optional loss term (e.g., extra infiltration/evaporation). Kept 0.0 by default
# because runoff coefficient C already accounts for initial surface losses in
# the Rational Method — avoiding double-counting!
ADDITIONAL_LOSS_RATE_M3_PER_S = 0.0

# Qualitative accumulation volume thresholds (m^3) — SIMULATED screening bands
# Note: volume (m^3) is NOT flood depth (m)! Never claim depth without area/DEM.
ACCUMULATION_RISK_THRESHOLDS_M3 = {
    "low": 1000.0,
    "moderate": 5000.0,
    "high": 15000.0,
}
# Simulated one-way series connection; not a surveyed municipal network.
SIMULATED_DRAINAGE_CONNECTIONS = (
    ("inlet_node", "collector_pipe"),
    ("collector_pipe", "main_trunk_outfall"),
)

def print_config_summary() -> None:
    """Print key settings so the developer can verify configuration quickly."""
    print("=== HydroCast Hydrology Config Summary ===")
    print(f"Study Area      : {STUDY_AREA_NAME}")
    print(f"Location ID     : {DEFAULT_LOCATION_ID}")
    print(f"Center (lat,lon): ({STUDY_AREA_LATITUDE}, {STUDY_AREA_LONGITUDE})")
    print(f"Local Timezone  : {LOCAL_TIMEZONE}")
    print(f"Catchment Area  : {CATCHMENT_AREAS_KM2[DEFAULT_LOCATION_ID]} km^2 (None = missing from GIS)")
    print(f"Default C value : {DEFAULT_RUNOFF_COEFFICIENT} ({DEFAULT_LAND_USE})")
    print(f"Timestep        : {SIMULATION_TIMESTEP_SECONDS} s")
    print(f"Drainage Status : {DRAINAGE_DATA_STATUS}")
    print(f"Outputs Folder  : {OUTPUTS_DIR}")


if __name__ == "__main__":
    print_config_summary()