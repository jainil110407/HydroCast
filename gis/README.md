# HydroCast — GIS Module (`gis/`)

Owned by **Member 1 (GIS and Geographical Data Engineer)**.  
This module prepares clean, repeatable geospatial datasets for:
- **Member 2 (`hydrology/`):** terrain elevation grid for runoff/drainage context
- **Member 3 (`ai_model/`):** elevation & potentially low-lying features linked by stable IDs
- **Member 4 (`backend/`):** road network graph (`from_node`, `to_node`, `oneway`, `length_m`, `elevation_m`)
- **Member 5 (`frontend/`):** ready-to-render `EPSG:4326` GeoJSON layers

---

## 1. Demo Area

- **Location:** Option A — Sayajigunj – Alkapuri – Akota corridor, Vadodara, Gujarat, India (includes the Vishwamitri River corridor)
- **Bounding Box (`EPSG:4326`, `(west, south, east, north)`):** `(73.1650, 22.2900, 73.1900, 22.3150)`
- **Approximate Size:** ~2.6 km × 2.8 km
- **Processing Buffer:** 500 m added on all 4 sides during DEM clipping, reprojection, and low-area filtering to prevent edge errors

---

## 2. Folder Structure

```text
gis/
├── data/
│   ├── raw/              # Downloaded raw DEM tile (NOT committed)
│   └── processed/        # Buffered/clipped rasters & cached GraphML (NOT committed)
├── outputs/              # Final EPSG:4326 GeoJSON files (committed)
│   ├── elevation.geojson
│   ├── roads.geojson
│   └── flood_prone_areas.geojson
├── scripts/
│   ├── config.py              # All settings: bbox, CRS, paths, thresholds
│   ├── process_dem.py         # Download, buffer-clip, reproject, export elevation.geojson
│   ├── extract_roads.py       # OSMnx road extraction, length & elevation, export roads.geojson
│   ├── identify_low_areas.py  # Relative elevation + depression filling -> flood_prone_areas.geojson
│   └── validate_outputs.py    # Automated checks for schema, CRS, IDs, nulls, validity
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 3. Coordinate Reference Systems (CRS)

- **Calculations (distances, buffers, areas, raster grid):** `EPSG:32643` (WGS 84 / UTM Zone 43N, units in **meters**). Valid longitude range is `72°E–78°E`; Vadodara (~`73.18°E`) sits well inside this zone.
- **All GeoJSON exports:** `EPSG:4326` (WGS 84 latitude/longitude in **degrees**).

---

## 4. Data Sources, Licences & Attribution

### Elevation (DEM)
- **Dataset:** Copernicus DEM GLO-30 Public (30 m DSM, tile `Copernicus_DSM_COG_10_N22_00_E073_00_DEM`)
- **URL:** https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N22_00_E073_00_DEM/Copernicus_DSM_COG_10_N22_00_E073_00_DEM.tif
- **Registry:** https://registry.opendata.aws/copernicus-dem
- **Download Date:** `[YYYY-MM-DD — replace with your actual date]`
- **Licence:** Copernicus DEM/WorldDEM-30 free & open public licence
- **Attribution:**
  > Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
- **Disclaimer:**
  > The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

### Road Network
- **Dataset:** OpenStreetMap drivable road network extracted via OSMnx v2 (`network_type="drive"`)
- **Download Date:** `[YYYY-MM-DD — replace with your actual date]`
- **Licence:** Open Database Licence (ODbL)
- **Attribution:** `© OpenStreetMap contributors`

---

## 5. Output Data Dictionary (Schema)

All files are exported in **`EPSG:4326`** and use **`null`** for missing values (never `"nan"` or empty strings). IDs (`cell_id`, `road_id`, `area_id`) remain **deterministic** when re-run on the same cached input data.

### `outputs/elevation.geojson` (`Polygon`, ~30 m × 30 m grid cells)
Summary: `[N cells — fill from validate_outputs.py]`, elevation range `[min–max m]`.

| Field | Type | Description |
|---|---|---|
| `cell_id` | string | Unique deterministic cell ID (`CELL_r0000_c0000`, based on demo-grid row/col) |
| `elevation_m` | float | Surface elevation in meters (Copernicus GLO-30 DSM, rounded to 2 decimals) |

### `outputs/roads.geojson` (`LineString`)
Summary: `[N road segments — fill from validate_outputs.py]`, `[N missing names as null]`.

| Field | Type | Description |
|---|---|---|
| `road_id` | string | Unique deterministic ID (`RD_<from_node>_<to_node>_<key>`) |
| `from_node` | int64 | OpenStreetMap start node ID (for Member 4 routing graph) |
| `to_node` | int64 | OpenStreetMap end node ID (for Member 4 routing graph) |
| `name` | string \| null | Street name from OSM, or `null` if untagged |
| `road_type` | string \| null | OSM `highway` class (e.g., `primary`, `residential`, `tertiary`) |
| `oneway` | boolean | `true` if one-way street, `false` otherwise |
| `length_m` | float | Segment length in meters calculated in `EPSG:32643` |
| `elevation_m` | float \| null | Mean elevation (m) sampled every ~30 m along the road from the buffered DEM |

### `outputs/flood_prone_areas.geojson` (`Polygon` / `MultiPolygon`)
Summary: `[N clusters — fill from validate_outputs.py]`.

| Field | Type | Description |
|---|---|---|
| `area_id` | string | Deterministic cluster ID (`AREA_0001`, ...), sorted by smallest `cell_id` |
| `cell_ids` | list[string] | Sorted list of `cell_id`s inside this cluster (matches `elevation.geojson`) |
| `mean_elevation_m` | float | Mean DSM elevation (m) across the cells in this cluster |
| `method` | string | `relative_elevation_and_depression`, `relative_elevation_only`, or `depression_only` |
| `status` | string | Always `"potential_low_lying_unverified"` |

---

## 6. Low-Area Detection Thresholds (`scripts/config.py`)

Both checks are computed on the **500 m buffered `EPSG:32643` DEM**, then cropped to the demo grid:
1. **Relative elevation:** `cell_elev - local_median <= REL_ELEV_THRESHOLD_M` (`-0.8` m over a `NEIGHBOR_WINDOW_PX = 9` ≈ 270 m × 270 m window).
2. **Terrain depression:** `priority_flood_filled_elev - cell_elev >= DEPRESSION_THRESHOLD_M` (`0.3` m).
3. **Noise filter:** connected 8-neighbor clusters with fewer than `MIN_CLUSTER_CELLS = 2` cells are dropped.

To test different thresholds, edit `gis/scripts/config.py` and re-run `identify_low_areas.py` + `validate_outputs.py`.

---

## 7. How to Reproduce (Windows PowerShell)

```powershell
cd HydroCast\gis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python scripts\process_dem.py
python scripts\extract_roads.py
python scripts\identify_low_areas.py
python scripts\validate_outputs.py
```

---

## 8. Assumptions & Limitations (Honesty Notes)

- **Low elevation ≠ proven flooding:** Terrain outputs only mark *potentially low-lying* areas (`"potential_low_lying_unverified"`). They do **not** confirm historical or future flooding without hydrological validation.
- **DSM, not DTM:** Copernicus GLO-30 is a **Digital Surface Model (DSM)** that includes heights of buildings, trees, and flyovers—not bare ground elevation.
- **30 m resolution limits:** Each 30 m × 30 m pixel averages elevation and cannot capture narrow underpasses (e.g., Akota/Jetalpur underpasses), curbs, small lanes, or stormwater drains.
- **No drainage or rainfall physics:** This module contains no rainfall-runoff, river-level, sewer, or pump data (handled separately by Member 2 in `hydrology/`).
- **OpenStreetMap completeness:** Street names and tags come from volunteer mapping; missing names are exported honestly as `null`.