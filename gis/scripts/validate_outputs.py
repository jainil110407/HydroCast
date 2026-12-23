"""
Step 6: Validate all HydroCast GIS output GeoJSON files before sharing
with the team or opening a Pull Request.
"""

import json
import sys
from pathlib import Path
import geopandas as gpd

import config


def check(condition: bool, label: str, errors: list[str], detail: str = "") -> None:
    """Record a pass/fail check and print a clear result line."""
    if condition:
        print(f"  [PASS] {label}" + (f" ({detail})" if detail else ""))
    else:
        msg = f"{label}" + (f" -> {detail}" if detail else "")
        print(f"  [FAIL] {msg}")
        errors.append(msg)


def load_geojson_pair(path: Path, name: str, errors: list[str]):
    """Load both raw JSON dict and GeoDataFrame for thorough validation."""
    if not path.exists():
        check(False, f"{name} exists", errors, f"missing {path}")
        return None, None
    check(True, f"{name} exists", errors, f"{path.stat().st_size / 1024:.1f} KB")

    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        check(raw.get("type") == "FeatureCollection", f"{name} valid FeatureCollection", errors)
    except Exception as exc:
        check(False, f"{name} valid JSON", errors, str(exc))
        return None, None

    try:
        gdf = gpd.read_file(path)
        check(gdf.crs is not None and gdf.crs.to_epsg() == 4326,
              f"{name} CRS is EPSG:4326", errors, f"found {gdf.crs}")
    except Exception as exc:
        check(False, f"{name} readable by GeoPandas", errors, str(exc))
        return raw, None

    return raw, gdf


def check_bounds_in_vadodara(gdf: gpd.GeoDataFrame, name: str, errors: list[str]) -> None:
    """Sanity-check that coordinates lie in/around Vadodara demo bbox (+small margin)."""
    if len(gdf) == 0:
        return
    minx, miny, maxx, maxy = gdf.total_bounds
    w, s, e, n = config.DEMO_BBOX
    # Allow ~0.02 deg (~2 km) margin for roads crossing bbox boundary
    ok = (minx >= w - 0.02) and (maxx <= e + 0.02) and (miny >= s - 0.02) and (maxy <= n + 0.02)
    check(ok, f"{name} bounds inside Vadodara area", errors,
          f"[{minx:.4f}, {miny:.4f}, {maxx:.4f}, {maxy:.4f}]")


def main() -> None:
    errors: list[str] = []

    # ------------------------------------------------------------------
    # 1. elevation.geojson
    # ------------------------------------------------------------------
    print("\n=== Checking elevation.geojson ===")
    _, elev_gdf = load_geojson_pair(config.ELEVATION_GEOJSON_PATH, "elevation.geojson", errors)
    elev_cell_ids = set()

    if elev_gdf is not None:
        req = ["cell_id", "elevation_m"]
        missing = [c for c in req if c not in elev_gdf.columns]
        check(not missing, "Required columns present", errors,
              f"missing={missing}" if missing else ", ".join(req))
        check(len(elev_gdf) > 0, "Non-empty rows", errors, f"{len(elev_gdf)} cells")
        check(elev_gdf["cell_id"].is_unique, "cell_id values unique", errors)
        check(elev_gdf["elevation_m"].notna().all(), "No null elevation_m", errors)
        check(elev_gdf.geometry.notna().all() and (~elev_gdf.geometry.is_empty).all(),
              "No empty geometries", errors)
        check(bool(elev_gdf.geometry.is_valid.all()), "All geometries valid", errors)
        check(bool(elev_gdf.geom_type.isin(["Polygon"]).all()),
              "All geometries are Polygon", errors)
        check_bounds_in_vadodara(elev_gdf, "elevation.geojson", errors)
        elev_cell_ids = set(elev_gdf["cell_id"].tolist())
        print(f"  [INFO] elevation_m range: min={elev_gdf['elevation_m'].min():.2f} m, "
              f"max={elev_gdf['elevation_m'].max():.2f} m")

    # ------------------------------------------------------------------
    # 2. roads.geojson
    # ------------------------------------------------------------------
    print("\n=== Checking roads.geojson ===")
    roads_raw, roads_gdf = load_geojson_pair(config.ROADS_GEOJSON_PATH, "roads.geojson", errors)

    if roads_gdf is not None:
        req = ["road_id", "from_node", "to_node", "name", "road_type",
               "oneway", "length_m", "elevation_m"]
        missing = [c for c in req if c not in roads_gdf.columns]
        check(not missing, "Required columns present", errors,
              f"missing={missing}" if missing else ", ".join(req))
        check(len(roads_gdf) > 0, "Non-empty rows", errors, f"{len(roads_gdf)} roads")
        check(roads_gdf["road_id"].is_unique, "road_id values unique", errors)
        check((roads_gdf["length_m"] > 0).all(), "All length_m > 0", errors)
        check(bool(roads_gdf["oneway"].isin([True, False]).all()),
              "oneway is strictly boolean", errors)
        check(roads_gdf.geometry.notna().all() and (~roads_gdf.geometry.is_empty).all(),
              "No empty geometries", errors)
        check(bool(roads_gdf.geometry.is_valid.all()), "All geometries valid", errors)
        check(bool(roads_gdf.geom_type.isin(["LineString", "MultiLineString"]).all()),
              "All geometries are LineString/MultiLineString", errors)
        check_bounds_in_vadodara(roads_gdf, "roads.geojson", errors)

        if roads_raw is not None:
            bad_nulls = 0
            for feat in roads_raw.get("features", []):
                props = feat.get("properties", {})
                for key in ("name", "road_type"):
                    val = props.get(key)
                    if isinstance(val, str) and val.strip().lower() in {"", "nan", "none", "null"}:
                        bad_nulls += 1
            check(bad_nulls == 0, "Missing strings stored as JSON null (not 'nan'/'')",
                  errors, f"bad_values={bad_nulls}")

        print(f"  [INFO] length_m range: min={roads_gdf['length_m'].min():.2f} m, "
              f"max={roads_gdf['length_m'].max():.2f} m")
        print(f"  [INFO] Missing road names (null): {int(roads_gdf['name'].isna().sum())}")
        print(f"  [INFO] Missing road elevations (null): {int(roads_gdf['elevation_m'].isna().sum())}")

    # ------------------------------------------------------------------
    # 3. flood_prone_areas.geojson
    # ------------------------------------------------------------------
    print("\n=== Checking flood_prone_areas.geojson ===")
    flood_raw, flood_gdf = load_geojson_pair(
        config.FLOOD_AREAS_GEOJSON_PATH, "flood_prone_areas.geojson", errors
    )

    if flood_gdf is not None:
        req = ["area_id", "cell_ids", "mean_elevation_m", "method", "status"]
        missing = [c for c in req if c not in flood_gdf.columns]
        check(not missing, "Required columns present", errors,
              f"missing={missing}" if missing else ", ".join(req))
        check(flood_gdf["area_id"].is_unique, "area_id values unique", errors)
        if len(flood_gdf) > 0:
            check(bool((flood_gdf["status"] == "potential_low_lying_unverified").all()),
                  "status is 'potential_low_lying_unverified' for all rows", errors)
            check(flood_gdf.geometry.notna().all() and (~flood_gdf.geometry.is_empty).all(),
                  "No empty geometries", errors)
            check(bool(flood_gdf.geometry.is_valid.all()), "All geometries valid", errors)
            check(bool(flood_gdf.geom_type.isin(["Polygon", "MultiPolygon"]).all()),
                  "All geometries are Polygon/MultiPolygon", errors)
            check_bounds_in_vadodara(flood_gdf, "flood_prone_areas.geojson", errors)

            if flood_raw is not None and elev_cell_ids:
                unknown_cells = set()
                for feat in flood_raw.get("features", []):
                    cids = feat.get("properties", {}).get("cell_ids", [])
                    if not isinstance(cids, list) or len(cids) == 0:
                        errors.append(f"Empty or non-list cell_ids in {feat.get('properties', {}).get('area_id')}")
                        continue
                    for cid in cids:
                        if cid not in elev_cell_ids:
                            unknown_cells.add(cid)
                check(len(unknown_cells) == 0,
                      "All cell_ids exist in elevation.geojson", errors,
                      f"unknown={len(unknown_cells)}")
        print(f"  [INFO] Total potentially low-lying clusters: {len(flood_gdf)}")

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print("\n=== Validation Summary ===")
    if errors:
        print(f"[FAILED] {len(errors)} check(s) failed:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print("[ALL CHECKS PASSED] Your 3 GeoJSON outputs are valid and ready for the team!")


if __name__ == "__main__":
    main()