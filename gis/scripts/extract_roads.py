"""
Step 4: Download OpenStreetMap drivable road network with OSMnx,
calculate length in EPSG:32643, sample elevation from the buffered DEM,
and export deterministic outputs/roads.geojson in EPSG:4326.
"""

from datetime import datetime, timezone
import numpy as np
import geopandas as gpd
import osmnx as ox
import rasterio
from shapely.geometry import LineString

import config


def clean_osm_tag(value) -> str | None:
    """Convert OSM tag (string, list, NaN, or None) into a clean string or None."""
    if value is None:
        return None
    if isinstance(value, (list, tuple, set)):
        parts = [str(v).strip() for v in value if v is not None and str(v).strip() != ""]
        return ", ".join(dict.fromkeys(parts)) if parts else None
    if isinstance(value, float) and np.isnan(value):
        return None
    text = str(value).strip()
    return text if text != "" else None


def clean_oneway(value) -> bool:
    """Convert OSM oneway tag into a strict Python bool."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (list, tuple)):
        return any(clean_oneway(v) for v in value)
    if value is None:
        return False
    return str(value).strip().lower() in {"true", "1", "yes"}


def load_or_download_graph():
    """Load saved raw GraphML if available; otherwise download from OpenStreetMap."""
    config.DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    if config.ROADS_RAW_GRAPHML_PATH.exists():
        print(f"[INFO] Loading cached road graph: {config.ROADS_RAW_GRAPHML_PATH}")
        return ox.load_graphml(config.ROADS_RAW_GRAPHML_PATH)

    print(f"[INFO] Downloading OSM '{config.OSM_NETWORK_TYPE}' roads for bbox {config.DEMO_BBOX}...")
    # OSMnx v2 expects bbox=(west, south, east, north)
    G = ox.graph.graph_from_bbox(
        bbox=config.DEMO_BBOX,
        network_type=config.OSM_NETWORK_TYPE,
        simplify=True,
        retain_all=False,
    )
    ox.save_graphml(G, config.ROADS_RAW_GRAPHML_PATH)
    downloaded_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    print(f"[INFO] Saved raw road graph ({len(G.nodes)} nodes, {len(G.edges)} edges) on {downloaded_utc}")
    return G


def sample_line_elevation(line: LineString, src: rasterio.DatasetReader) -> float | None:
    """Sample mean elevation (m) along a LineString (already in raster's CRS)."""
    if line is None or line.is_empty:
        return None

    length = line.length
    n_steps = max(2, int(np.ceil(length / config.OSM_ROAD_SAMPLE_STEP_M)) + 1)
    distances = np.linspace(0.0, length, n_steps)
    coords = []
    for d in distances:
        pt = line.interpolate(d)
        coords.append((pt.x, pt.y))

    values = []
    nodata = src.nodata
    for val_arr in src.sample(coords):
        val = float(val_arr[0])
        if np.isnan(val):
            continue
        if nodata is not None and val == nodata:
            continue
        values.append(val)

    if not values:
        return None
    return round(float(np.mean(values)), 2)


def build_roads_geojson(G) -> None:
    """Convert graph edges to GeoDataFrame, compute length & elevation, export GeoJSON."""
    if not config.BUFFERED_DEM_32643_PATH.exists():
        raise FileNotFoundError(
            f"Missing {config.BUFFERED_DEM_32643_PATH}. Run scripts/process_dem.py first."
        )

    # Convert graph edges to GeoDataFrame (MultiIndex: u, v, key)
    edges = ox.graph_to_gdfs(G, nodes=False, edges=True, fill_edge_geometry=True)
    edges = edges.reset_index()  # brings u, v, key out as normal columns

    # Project to EPSG:32643 (meters) for accurate length & DEM sampling
    edges_metric = edges.to_crs(config.CRS_METRIC)

    # Sample mean elevation along each road from buffered DEM
    with rasterio.open(config.BUFFERED_DEM_32643_PATH) as src:
        elevations = [sample_line_elevation(geom, src) for geom in edges_metric.geometry]

    # Build clean output table with exact required columns
    out_metric = gpd.GeoDataFrame(
        {
            "road_id": [
                f"RD_{int(u)}_{int(v)}_{int(k)}"
                for u, v, k in zip(edges_metric["u"], edges_metric["v"], edges_metric["key"])
            ],
            "from_node": edges_metric["u"].astype("int64"),
            "to_node": edges_metric["v"].astype("int64"),
            "name": [clean_osm_tag(v) for v in edges_metric["name"]]
            if "name" in edges_metric.columns
            else [None] * len(edges_metric),
            "road_type": [clean_osm_tag(v) for v in edges_metric["highway"]]
            if "highway" in edges_metric.columns
            else [None] * len(edges_metric),
            "oneway": [clean_oneway(v) for v in edges_metric["oneway"]]
            if "oneway" in edges_metric.columns
            else [False] * len(edges_metric),
            "length_m": [round(float(g.length), 2) for g in edges_metric.geometry],
            "elevation_m": elevations,
        },
        geometry=edges_metric.geometry,
        crs=config.CRS_METRIC,
    )

    # Sort deterministically so re-runs always output rows in the exact same order
    out_metric = out_metric.sort_values(
        by=["from_node", "to_node", "road_id"]
    ).reset_index(drop=True)

    # Export in EPSG:4326 (WGS 84)
    out_export = out_metric.to_crs(config.CRS_GEO)
    out_export.to_file(config.ROADS_GEOJSON_PATH, driver="GeoJSON")

    missing_names = int(out_export["name"].isna().sum())
    missing_elev = int(out_export["elevation_m"].isna().sum())
    total_km = float(out_export["length_m"].sum()) / 1000.0
    print(f"[INFO] Exported {len(out_export)} road segments ({total_km:.2f} total km)")
    print(f"[INFO] Missing road names (exported as null): {missing_names}")
    print(f"[INFO] Missing elevations (exported as null): {missing_elev}")
    print(f"[INFO] Output saved to: {config.ROADS_GEOJSON_PATH}")


def main() -> None:
    G = load_or_download_graph()
    build_roads_geojson(G)
    print("[DONE] Step 4 complete!")


if __name__ == "__main__":
    main()