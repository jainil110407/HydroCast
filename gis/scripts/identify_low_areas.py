"""
Step 5: Identify potentially low-lying areas by combining:
  1) Relative elevation (cell minus local neighborhood median)
  2) Terrain depressions (Priority-Flood filled surface minus original DEM)

Both are computed on the BUFFERED EPSG:32643 DEM to avoid edge errors,
then cropped to the exact demo-area grid so cell_ids match elevation.geojson.

Exports outputs/flood_prone_areas.geojson in EPSG:4326 with
status = "potential_low_lying_unverified".
"""

import heapq
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.windows import from_bounds
from scipy.ndimage import median_filter, label
from shapely.geometry import box
from shapely.ops import unary_union

import config


def fill_depressions_priority_flood(elev: np.ndarray, valid_mask: np.ndarray) -> np.ndarray:
    """
    Fill terrain depressions using the Priority-Flood algorithm (min-heap).
    Runs inward from outer boundary cells and returns the filled elevation array.
    """
    rows, cols = elev.shape
    filled = elev.copy()
    visited = np.zeros((rows, cols), dtype=bool)
    heap: list[tuple[float, int, int]] = []

    # Push all valid edge pixels (and valid pixels touching invalid/nodata cells)
    for r in range(rows):
        for c in range(cols):
            if not valid_mask[r, c]:
                visited[r, c] = True
                continue
            is_border = (r == 0 or r == rows - 1 or c == 0 or c == cols - 1)
            if is_border:
                visited[r, c] = True
                heapq.heappush(heap, (float(elev[r, c]), r, c))

    # 8-direction neighbor offsets (N, S, E, W, and diagonals)
    neighbors = [(-1, -1), (-1, 0), (-1, 1),
                 (0, -1),           (0, 1),
                 (1, -1),  (1, 0),  (1, 1)]

    while heap:
        z, r, c = heapq.heappop(heap)
        for dr, dc in neighbors:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and not visited[nr, nc]:
                visited[nr, nc] = True
                # A neighbor cannot drain below the current spillway height z
                nz = max(float(elev[nr, nc]), z)
                filled[nr, nc] = nz
                heapq.heappush(heap, (nz, nr, nc))

    return filled


def compute_local_median(elev: np.ndarray, valid_mask: np.ndarray, window_px: int) -> np.ndarray:
    """Compute local neighborhood median while safely handling nodata cells."""
    safe = elev.copy()
    global_med = float(np.median(elev[valid_mask]))
    safe[~valid_mask] = global_med
    return median_filter(safe, size=window_px, mode="nearest")


def determine_cluster_method(has_rel: bool, has_dep: bool) -> str:
    """Describe clearly which method(s) flagged the cells inside a cluster."""
    if has_rel and has_dep:
        return "relative_elevation_and_depression"
    if has_rel:
        return "relative_elevation_only"
    return "depression_only"


def main() -> None:
    if not config.BUFFERED_DEM_32643_PATH.exists() or not config.CLIPPED_DEM_32643_PATH.exists():
        raise FileNotFoundError(
            "Missing processed DEM rasters. Run scripts/process_dem.py first."
        )

    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Read buffered metric DEM (EPSG:32643)
    with rasterio.open(config.BUFFERED_DEM_32643_PATH) as buf_src:
        buf_elev = buf_src.read(1).astype("float32")
        buf_nodata = buf_src.nodata
        buf_transform = buf_src.transform
        buf_bounds = buf_src.bounds

        # 2. Read exact demo-area bounds/transform to slice back after filtering
        with rasterio.open(config.CLIPPED_DEM_32643_PATH) as demo_src:
            demo_elev = demo_src.read(1).astype("float32")
            demo_transform = demo_src.transform
            demo_bounds = demo_src.bounds
            demo_rows, demo_cols = demo_elev.shape

    valid_mask = ~np.isnan(buf_elev)
    if buf_nodata is not None:
        valid_mask &= buf_elev != buf_nodata

    # 3. Signal A: relative elevation compared with local neighborhood median
    local_med = compute_local_median(buf_elev, valid_mask, config.NEIGHBOR_WINDOW_PX)
    rel_elev = buf_elev - local_med
    rel_flag_buf = valid_mask & (rel_elev <= config.REL_ELEV_THRESHOLD_M)

    # 4. Signal B: terrain depressions via Priority-Flood filling
    filled_dem = fill_depressions_priority_flood(buf_elev, valid_mask)
    dep_depth = filled_dem - buf_elev
    dep_flag_buf = valid_mask & (dep_depth >= config.DEPRESSION_THRESHOLD_M)

    # 5. Slice masks from buffered raster down to the exact demo-area grid
    win = from_bounds(*demo_bounds, transform=buf_transform)
    r0 = int(round(win.row_off))
    c0 = int(round(win.col_off))
    rel_flag = rel_flag_buf[r0:r0 + demo_rows, c0:c0 + demo_cols]
    dep_flag = dep_flag_buf[r0:r0 + demo_rows, c0:c0 + demo_cols]

    # Safety check: shapes must match the demo raster exactly
    if rel_flag.shape != (demo_rows, demo_cols):
        raise RuntimeError(
            f"Window alignment mismatch: got {rel_flag.shape}, expected {(demo_rows, demo_cols)}. "
            f"Buffer bounds={buf_bounds}, demo bounds={demo_bounds}"
        )

    demo_valid = ~np.isnan(demo_elev) & (demo_elev != -9999.0)
    combined_flag = demo_valid & (rel_flag | dep_flag)

    print(f"[INFO] Thresholds: window={config.NEIGHBOR_WINDOW_PX} px, "
          f"rel_elev<={config.REL_ELEV_THRESHOLD_M} m, "
          f"depression>={config.DEPRESSION_THRESHOLD_M} m, "
          f"min_cluster={config.MIN_CLUSTER_CELLS} cells")
    print(f"[INFO] Flagged cells: rel_elev={int((demo_valid & rel_flag).sum())}, "
          f"depression={int((demo_valid & dep_flag).sum())}, "
          f"combined={int(combined_flag.sum())}")

    # 6. Group connected flagged pixels (8-connectivity) into area clusters
    structure_8 = np.ones((3, 3), dtype=int)
    labeled, num_features = label(combined_flag, structure=structure_8)

    clusters = []
    for cluster_idx in range(1, num_features + 1):
        coords = np.argwhere(labeled == cluster_idx)
        if len(coords) < config.MIN_CLUSTER_CELLS:
            continue

        cell_ids = []
        cell_elevs = []
        cell_polys = []
        has_rel = False
        has_dep = False

        for r, c in coords:
            cell_ids.append(f"CELL_r{int(r):04d}_c{int(c):04d}")
            cell_elevs.append(float(demo_elev[r, c]))
            has_rel = has_rel or bool(rel_flag[r, c])
            has_dep = has_dep or bool(dep_flag[r, c])

            x_left, y_top = demo_transform * (int(c), int(r))
            x_right, y_bottom = demo_transform * (int(c) + 1, int(r) + 1)
            cell_polys.append(
                box(min(x_left, x_right), min(y_top, y_bottom),
                    max(x_left, x_right), max(y_top, y_bottom))
            )

        cell_ids.sort()
        clusters.append({
            "sort_key": cell_ids[0],
            "cell_ids": cell_ids,
            "mean_elevation_m": round(float(np.mean(cell_elevs)), 2),
            "method": determine_cluster_method(has_rel, has_dep),
            "status": "potential_low_lying_unverified",
            "geometry": unary_union(cell_polys),
        })

    # 7. Sort deterministically before assigning AREA_0001, AREA_0002, ...
    clusters.sort(key=lambda item: item["sort_key"])
    records = []
    geometries = []
    for idx, item in enumerate(clusters, start=1):
        records.append({
            "area_id": f"AREA_{idx:04d}",
            "cell_ids": item["cell_ids"],
            "mean_elevation_m": item["mean_elevation_m"],
            "method": item["method"],
            "status": item["status"],
        })
        geometries.append(item["geometry"])

    if records:
        gdf_metric = gpd.GeoDataFrame(records, geometry=geometries, crs=config.CRS_METRIC)
    else:
        # Handle edge case where strict thresholds find 0 clusters
        gdf_metric = gpd.GeoDataFrame(
            columns=["area_id", "cell_ids", "mean_elevation_m", "method", "status", "geometry"],
            geometry="geometry",
            crs=config.CRS_METRIC,
        )

    gdf_export = gdf_metric.to_crs(config.CRS_GEO)
    gdf_export.to_file(config.FLOOD_AREAS_GEOJSON_PATH, driver="GeoJSON")

    print(f"[INFO] Kept {len(gdf_export)} potentially low-lying clusters "
          f"(>= {config.MIN_CLUSTER_CELLS} cells)")
    if records:
        method_counts = gdf_export["method"].value_counts().to_dict()
        print(f"[INFO] By method: {method_counts}")
    print(f"[INFO] Exported EPSG:4326 GeoJSON: {config.FLOOD_AREAS_GEOJSON_PATH}")
    print("[DONE] Step 5 complete!")


if __name__ == "__main__":
    main()