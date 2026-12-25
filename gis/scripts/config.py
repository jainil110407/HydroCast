"""
Central configuration for HydroCast GIS module (Member 1).
All scripts import settings from this single file.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Folder paths (automatically relative to HydroCast/gis/)
# ---------------------------------------------------------------------------
GIS_DIR = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = GIS_DIR / "data" / "raw"
DATA_PROCESSED_DIR = GIS_DIR / "data" / "processed"
OUTPUTS_DIR = GIS_DIR / "outputs"

# ---------------------------------------------------------------------------
# 2. Demo area: Full Vadodara (includes New Sama, Karelibaug, Alkapuri,
#    Sayajigunj, Akota, Manjalpur, Harni)
#    Format: (west_lon, south_lat, east_lon, north_lat) in EPSG:4326
# ---------------------------------------------------------------------------
DEMO_AREA_NAME = "Vadodara City (incl. New Sama)"
DEMO_BBOX = (73.1400, 22.2550, 73.2400, 22.3600)

# Extra margin around DEMO_BBOX (in meters) to prevent edge errors
BUFFER_M = 500.0

# ---------------------------------------------------------------------------
# 3. Coordinate Reference Systems (CRS)
# ---------------------------------------------------------------------------
CRS_GEO = "EPSG:4326"     # Export GeoJSON in WGS 84 (degrees)
CRS_METRIC = "EPSG:32643" # Calculate distances/areas in UTM Zone 43N (meters, 72E-78E)

# ---------------------------------------------------------------------------
# 4. Elevation (DEM) source: Copernicus GLO-30 Public (AWS Open Data)
# ---------------------------------------------------------------------------
DEM_SOURCE_NAME = "Copernicus DEM GLO-30 (DSM, ~30 m)"
DEM_TILE_NAME = "Copernicus_DSM_COG_10_N22_00_E073_00_DEM"
DEM_SOURCE_URL = (
    f"https://copernicus-dem-30m.s3.amazonaws.com/{DEM_TILE_NAME}/{DEM_TILE_NAME}.tif"
)
DEM_LICENSE = "Copernicus DEM/WorldDEM-30 free & open public license"
DEM_ATTRIBUTION = (
    "Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and "
    "© Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS "
    "by the European Union and ESA; all rights reserved."
)
DEM_TARGET_RES_M = 60.0

# Raw & processed raster paths
RAW_DEM_PATH = DATA_RAW_DIR / "copernicus_glo30_N22_E073.tif"
BUFFERED_DEM_4326_PATH = DATA_PROCESSED_DIR / "dem_buffered_4326.tif"
BUFFERED_DEM_32643_PATH = DATA_PROCESSED_DIR / "dem_buffered_32643.tif"
CLIPPED_DEM_32643_PATH = DATA_PROCESSED_DIR / "dem_demo_32643.tif"

# ---------------------------------------------------------------------------
# 5. Output GeoJSON paths (all exported in EPSG:4326)
# ---------------------------------------------------------------------------
ELEVATION_GEOJSON_PATH = OUTPUTS_DIR / "elevation.geojson"
ROADS_GEOJSON_PATH = OUTPUTS_DIR / "roads.geojson"
FLOOD_AREAS_GEOJSON_PATH = OUTPUTS_DIR / "flood_prone_areas.geojson"

# ---------------------------------------------------------------------------
# 6. Thresholds for identify_low_areas.py (Step 5)
#    You can tune these later and re-run Step 5 to see how results change.
# ---------------------------------------------------------------------------
NEIGHBOR_WINDOW_PX = 9          # 9x9 pixels ≈ 270 m x 270 m local neighborhood
REL_ELEV_THRESHOLD_M = -0.8     # Flag cell if >= 0.8 m below local neighborhood median
DEPRESSION_THRESHOLD_M = 0.3    # Flag cell if filled-surface depth >= 0.3 m
MIN_CLUSTER_CELLS = 2           # Ignore isolated single-pixel noise
# ---------------------------------------------------------------------------
# 7. Road extraction settings for extract_roads.py (Step 4)
# ---------------------------------------------------------------------------
OSM_NETWORK_TYPE = "drive"       # drivable roads for safe-route prediction
OSM_ROAD_SAMPLE_STEP_M = 30.0    # sample elevation every ~30 m along each road
ROADS_RAW_GRAPHML_PATH = DATA_PROCESSED_DIR / "roads_raw.graphml"
ROADS_SOURCE_ATTRIBUTION = "© OpenStreetMap contributors (ODbL)"