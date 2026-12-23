"""
Step 3: Download Copernicus GLO-30 DEM, clip with buffer, reproject to EPSG:32643,
and export demo-area elevation grid to outputs/elevation.geojson (EPSG:4326).
"""

from datetime import datetime, timezone
import numpy as np
import requests
import geopandas as gpd
import rasterio
from rasterio.mask import mask
from rasterio.warp import calculate_default_transform, reproject, Resampling
from shapely.geometry import box
from pyproj import Transformer

import config


def ensure_dirs() -> None:
    """Create required folders if they do not exist yet."""
    for folder in (config.DATA_RAW_DIR, config.DATA_PROCESSED_DIR, config.OUTPUTS_DIR):
        folder.mkdir(parents=True, exist_ok=True)


def download_dem() -> None:
    """Download the raw 1x1 degree Copernicus GLO-30 tile if missing."""
    if config.RAW_DEM_PATH.exists() and config.RAW_DEM_PATH.stat().st_size > 0:
        print(f"[INFO] Raw DEM already exists: {config.RAW_DEM_PATH}")
        return

    print(f"[INFO] Downloading DEM from:\n       {config.DEM_SOURCE_URL}")
    response = requests.get(config.DEM_SOURCE_URL, stream=True, timeout=60)
    response.raise_for_status()

    temp_path = config.RAW_DEM_PATH.with_suffix(".tif.part")
    with open(temp_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                f.write(chunk)

    temp_path.rename(config.RAW_DEM_PATH)
    downloaded_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    size_mb = config.RAW_DEM_PATH.stat().st_size / (1024 * 1024)
    print(f"[INFO] Saved raw DEM ({size_mb:.1f} MB) on {downloaded_utc}")


def get_demo_and_buffered_boxes_metric() -> tuple[box, box]:
    """Return exact DEMO_BBOX and buffered box as Shapely polygons in EPSG:32643."""
    west, south, east, north = config.DEMO_BBOX
    to_metric = Transformer.from_crs(config.CRS_GEO, config.CRS_METRIC, always_xy=True)

    # Transform all 4 corners to handle slight rotation between lat/lon and UTM
    corners_lon = [west, east, east, west]
    corners_lat = [south, south, north, north]
    xs, ys = to_metric.transform(corners_lon, corners_lat)

    demo_box_m = box(min(xs), min(ys), max(xs), max(ys))
    buffered_box_m = demo_box_m.buffer(config.BUFFER_M, join_style=2)  # mitre = square corners
    return demo_box_m, buffered_box_m


def clip_raw_dem_with_buffer(buffered_box_m: box) -> None:
    """Clip raw 1x1 degree tile to buffered demo area (still in EPSG:4326)."""
    to_geo = Transformer.from_crs(config.CRS_METRIC, config.CRS_GEO, always_xy=True)
    minx, miny, maxx, maxy = buffered_box_m.bounds
    lon_min, lat_min = to_geo.transform(minx, miny)
    lon_max, lat_max = to_geo.transform(maxx, maxy)
    clip_geom = box(lon_min, lat_min, lon_max, lat_max)

    with rasterio.open(config.RAW_DEM_PATH) as src:
        print(f"[INFO] Raw DEM CRS: {src.crs}, size: {src.width}x{src.height}, nodata: {src.nodata}")
        out_image, out_transform = mask(src, [clip_geom], crop=True)
        out_meta = src.meta.copy()
        out_meta.update({
            "driver": "GTiff",
            "height": out_image.shape[1],
            "width": out_image.shape[2],
            "transform": out_transform,
            "nodata": -9999.0,
        })
        data = out_image.astype("float32")
        if src.nodata is not None:
            data = np.where(out_image == src.nodata, -9999.0, data)

    with rasterio.open(config.BUFFERED_DEM_4326_PATH, "w", **out_meta) as dst:
        dst.write(data)
    print(f"[INFO] Saved buffered DEM (EPSG:4326): {config.BUFFERED_DEM_4326_PATH}")


def reproject_to_metric() -> None:
    """Reproject buffered DEM from EPSG:4326 to EPSG:32643 at 30 m resolution."""
    with rasterio.open(config.BUFFERED_DEM_4326_PATH) as src:
        transform, width, height = calculate_default_transform(
            src.crs,
            config.CRS_METRIC,
            src.width,
            src.height,
            *src.bounds,
            resolution=config.DEM_TARGET_RES_M,
        )
        kwargs = src.meta.copy()
        kwargs.update({
            "crs": config.CRS_METRIC,
            "transform": transform,
            "width": width,
            "height": height,
            "nodata": -9999.0,
        })

        with rasterio.open(config.BUFFERED_DEM_32643_PATH, "w", **kwargs) as dst:
            reproject(
                source=rasterio.band(src, 1),
                destination=rasterio.band(dst, 1),
                src_transform=src.transform,
                src_crs=src.crs,
                src_nodata=src.nodata,
                dst_transform=transform,
                dst_crs=config.CRS_METRIC,
                dst_nodata=-9999.0,
                resampling=Resampling.bilinear,
            )
    print(f"[INFO] Saved buffered DEM (EPSG:32643, {config.DEM_TARGET_RES_M:.0f} m): "
          f"{config.BUFFERED_DEM_32643_PATH}")


def clip_to_demo_and_export_geojson(demo_box_m: box) -> None:
    """Clip buffered metric DEM to exact DEMO_BBOX and export outputs/elevation.geojson."""
    with rasterio.open(config.BUFFERED_DEM_32643_PATH) as src:
        out_image, out_transform = mask(src, [demo_box_m], crop=True, nodata=-9999.0)
        elev = out_image[0].astype("float32")
        out_meta = src.meta.copy()
        out_meta.update({
            "height": elev.shape[0],
            "width": elev.shape[1],
            "transform": out_transform,
            "nodata": -9999.0,
        })

    # Save exact demo-area raster (used by Step 4 & Step 5)
    with rasterio.open(config.CLIPPED_DEM_32643_PATH, "w", **out_meta) as dst:
        dst.write(elev, 1)

    rows, cols = elev.shape
    cell_ids = []
    elevations = []
    geometries = []

    for r in range(rows):
        for c in range(cols):
            val = float(elev[r, c])
            if np.isnan(val) or val == -9999.0:
                continue

            # Pixel bounding box in EPSG:32643 meters
            x_left, y_top = out_transform * (c, r)
            x_right, y_bottom = out_transform * (c + 1, r + 1)

            cell_ids.append(f"CELL_r{r:04d}_c{c:04d}")
            elevations.append(round(val, 2))
            geometries.append(box(min(x_left, x_right), min(y_top, y_bottom),
                                  max(x_left, x_right), max(y_top, y_bottom)))

    gdf_metric = gpd.GeoDataFrame(
        {"cell_id": cell_ids, "elevation_m": elevations},
        geometry=geometries,
        crs=config.CRS_METRIC,
    )
    gdf_export = gdf_metric.to_crs(config.CRS_GEO)
    gdf_export.to_file(config.ELEVATION_GEOJSON_PATH, driver="GeoJSON")

    valid_vals = np.array(elevations)
    print(f"[INFO] Demo grid shape: {rows} rows x {cols} cols ({len(gdf_export)} valid cells)")
    print(f"[INFO] Elevation range: min={valid_vals.min():.2f} m, "
          f"max={valid_vals.max():.2f} m, mean={valid_vals.mean():.2f} m")
    print(f"[INFO] Exported EPSG:4326 GeoJSON: {config.ELEVATION_GEOJSON_PATH}")


def main() -> None:
    ensure_dirs()
    download_dem()
    demo_box_m, buffered_box_m = get_demo_and_buffered_boxes_metric()
    clip_raw_dem_with_buffer(buffered_box_m)
    reproject_to_metric()
    clip_to_demo_and_export_geojson(demo_box_m)
    print("[DONE] Step 3 complete!")


if __name__ == "__main__":
    main()