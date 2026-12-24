# HydroCast AI Flood-Risk Screening

This component produces transparent, rule-based flood-risk screening predictions. It is not a trained machine-learning model: the project does not currently have historical, labeled flood events for supervised training or evaluation.

## Requirements

- Python 3.10 or later
- HydroCast input files in `gis/outputs/` and `hydrology/outputs/`

The current implementation uses only Python's standard library. No package installation is required.

## Run the prediction

From the repository root in PowerShell:

```powershell
python -m ai_model.predict
```

The script writes its response to:

```text
ai_model/outputs/flood_risk.json
```

Missing input files are reported as terminal warnings. Malformed JSON or an unexpected GeoJSON structure raises an error rather than being silently accepted.

## Run the tests

From the repository root in PowerShell:

```powershell
python -m unittest discover -s ai_model\tests -v
```

The tests use temporary files and do not alter the GIS or hydrology datasets.

## Inputs used

- `gis/outputs/elevation.geojson`: cell IDs and DSM elevation values.
- `gis/outputs/flood_prone_areas.geojson`: potential low-lying areas and their cell IDs.
- `hydrology/outputs/rainfall.json`: precipitation and rainfall intensity.
- Runoff, drainage outflow, and water accumulation values when non-null.

Rainfall is from a weather-model reanalysis/forecast source, not physical rain gauges. It is a single grid point and does not provide spatial rainfall variation across the study area.

## Interpreting predictions

The model applies configurable thresholds in `config.py` to produce `LOW`, `MODERATE`, `HIGH`, or `SEVERE` categories. These are provisional screening heuristics, not locally calibrated flood thresholds. A potential low-lying area is not proof of flooding.

A prediction's `data_quality` is `"incomplete"` if required values are missing. The response status is `"partial"` when at least one prediction has incomplete inputs, and `"unavailable"` when no predictions can be generated.

The model does not estimate flood depth. The 30 m DSM can include buildings and trees and does not resolve narrow underpasses, curbs, or drains. Simulated drainage capacity is not treated as a measured value.

## Output contract

The output JSON contains the backend response fields:

- `status`
- `model_status`
- `prediction_method`
- `predictions`
- `message`

Each prediction preserves available `location_id`, `cell_id`, and `area_id` identifiers, along with its timestamp, risk score/category, contributing factors, data quality, and source data types.