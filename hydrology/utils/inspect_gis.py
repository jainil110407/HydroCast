"""
Quick read-only check of Member 1's GIS GeoJSON outputs.
Helps verify study-area bounds and existing IDs before coding rainfall/runoff.
"""

import json
from pathlib import Path

# Path(__file__) is this script; .parent three times reaches HydroCast/
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GIS_OUTPUTS = REPO_ROOT / "gis" / "outputs"


def main() -> None:
    elev_path = GIS_OUTPUTS / "elevation.geojson"
    areas_path = GIS_OUTPUTS / "flood_prone_areas.geojson"

    with open(elev_path, "r", encoding="utf-8") as f:
        elev_data = json.load(f)

    with open(areas_path, "r", encoding="utf-8") as f:
        areas_data = json.load(f)

    elev_features = elev_data["features"]
    area_features = areas_data["features"]

    print(f"Elevation cells : {len(elev_features)}")
    print(f"Sample cell IDs : {elev_features[0]['properties']['cell_id']} ... {elev_features[-1]['properties']['cell_id']}")

    print(f"\nLow-lying clusters: {len(area_features)}")
    print("Top 3 largest clusters (by cell count):")
    ranked = sorted(area_features, key=lambda ft: len(ft["properties"]["cell_ids"]), reverse=True)
    for ft in ranked[:3]:
        p = ft["properties"]
        print(
            f"  {p['area_id']}: {len(p['cell_ids'])} cells | "
            f"mean_elev={p['mean_elevation_m']} m | status={p['status']}"
        )


if __name__ == "__main__":
    main()