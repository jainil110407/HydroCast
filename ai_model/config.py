from pathlib import Path


# Resolve all project paths from this file, so commands can run from any
# working directory.
AI_MODEL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = AI_MODEL_DIR.parent

GIS_OUTPUTS_DIR = PROJECT_ROOT / "gis" / "outputs"
HYDROLOGY_OUTPUTS_DIR = PROJECT_ROOT / "hydrology" / "outputs"
AI_MODEL_OUTPUTS_DIR = AI_MODEL_DIR / "outputs"

ELEVATION_FILE = GIS_OUTPUTS_DIR / "elevation.geojson"
FLOOD_PRONE_AREAS_FILE = GIS_OUTPUTS_DIR / "flood_prone_areas.geojson"
RAINFALL_FILE = HYDROLOGY_OUTPUTS_DIR / "rainfall.json"
RUNOFF_FILE = HYDROLOGY_OUTPUTS_DIR / "runoff.json"
DRAINAGE_FILE = HYDROLOGY_OUTPUTS_DIR / "drainage.json"
WATER_ACCUMULATION_FILE = HYDROLOGY_OUTPUTS_DIR / "water_accumulation.json"
FLOOD_RISK_OUTPUT_FILE = AI_MODEL_OUTPUTS_DIR / "flood_risk.json"

PREDICTION_METHOD = "rule_based_screening"

# These are provisional screening rules, not locally calibrated flood thresholds.
# Rainfall intensity is measured in millimeters per hour.
RAINFALL_INTENSITY_BANDS_MM_PER_HOUR = (
    (2.5, 10),
    (7.5, 20),
    (15.0, 30),
)
RAINFALL_SCORE_NO_DATA = 0

# A flagged low-lying feature is potential susceptibility, not proof of flooding.
LOW_LYING_AREA_SCORE = 20

# Optional hydrology inputs are unavailable in the current snapshot. These
# thresholds are placeholders for interpreting such values if they are added;
# they must be reviewed against valid local data before operational use.
RUNOFF_THRESHOLDS_M3_PER_SECOND = (0.5, 1.5, 3.0)
RUNOFF_SCORES = (10, 20, 30)

DRAINAGE_UTILIZATION_THRESHOLDS = (0.5, 0.8, 1.0)
DRAINAGE_UTILIZATION_SCORES = (10, 20, 30)

ACCUMULATION_THRESHOLDS_M3 = (100.0, 500.0, 1000.0)
ACCUMULATION_SCORES = (10, 20, 30)

# Final score is clamped to 0–100. Bands are inclusive at their lower bound.
RISK_CATEGORY_THRESHOLDS = (
    (0, "LOW"),
    (25, "MODERATE"),
    (50, "HIGH"),
    (75, "SEVERE"),
)
MAX_RISK_SCORE = 100
