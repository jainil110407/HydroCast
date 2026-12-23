# HydroCast Hydrology

HydroCast's hydrology module collects rainfall data and produces preliminary runoff, drainage, and water-storage estimates for the Sayajigunj–Alkapuri–Akota study area in Vadodara, Gujarat.

These outputs are **screening estimates**, not flood warnings, surveyed drainage data, or predictions of flood depth.

## Study area and identifiers

The GIS study-area bounding box is `(west, south, east, north) = (73.1650, 22.2900, 73.1900, 22.3150)`, in longitude and latitude degrees. See [the GIS README](../gis/README.md) and [GIS configuration](../gis/scripts/config.py).

Hydrology currently uses `VAD_ASA_DEMO` as a **proposed, unconfirmed** `location_id`. Confirm a shared ID with the team before treating it as final. Existing GIS identifiers such as `CELL_...`, `AREA_...`, and `RD_...` identify cells, potential low-area clusters, and roads respectively; they are not catchment IDs.

No validated catchment boundaries or catchment areas are currently available. The GIS study-grid area is not a watershed area and must not be substituted for one.

## Set up on Windows

From the HydroCast repository root, activate the existing virtual environment and install the hydrology dependencies:

```powershell
.\hydrology\.venv\Scripts\Activate.ps1
python -m pip install -r hydrology\requirements.txt
```

The requirements include `requests` for API calls and `tzdata` for timezone support on Windows.

If PowerShell blocks activation, run this in the current terminal and try activation again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\hydrology\.venv\Scripts\Activate.ps1
```

## Collect rainfall

Forecast data (the configured past and forecast hours):

```powershell
python -m hydrology.collection.rainfall_collector
```

Historical archive data for a date range:

```powershell
python -m hydrology.collection.rainfall_collector --mode historical --start 2025-07-01 --end 2025-07-03
```

The collector uses Open-Meteo's forecast API and historical archive API. It writes the processed result to `hydrology/outputs/rainfall.json` and saves a raw API response under `hydrology/data/raw/`.

Timestamps in processed records are displayed in `Asia/Kolkata`. Open-Meteo can snap a requested coordinate to a weather-model grid point; verify that the returned point is representative of the study area before using the data operationally.

### Rainfall interpretation and data labels

Hourly `precipitation_mm` is rainfall depth accumulated over an interval, not an instantaneous intensity. The collector calculates the interval-average intensity:

```text
average intensity (mm/hour) = precipitation (mm) / interval duration (hours)
```

For example, 10 mm accumulated over one hour corresponds to an interval-average intensity of 10 mm/hour. It does not describe the peak intensity within that hour.

Open-Meteo historical values are model/reanalysis data, not physical rain-gauge observations. Do not label them `OBSERVED`. The collector distinguishes `HISTORICAL` and `FORECAST`; `SIMULATED` marks model assumptions.

## Run the simulation pipeline

Run from the repository root, in this order:

```powershell
python -m hydrology.simulation.runoff_calculator
python -m hydrology.simulation.drainage_model
python -m hydrology.simulation.water_accumulation
```

The scripts read the previous stage's JSON output and write:

- `hydrology/outputs/runoff.json`
- `hydrology/outputs/drainage.json`
- `hydrology/outputs/water_accumulation.json`

Run the rainfall collector first if you need to refresh rainfall data. Each collector run replaces the processed `rainfall.json` output.

## Runoff method

The runoff calculator uses the Rational Method:

```text
Q = 0.278 × C × I × A
```

- `Q`: runoff rate in m³/s
- `C`: dimensionless runoff coefficient
- `I`: rainfall intensity in mm/hour
- `A`: catchment area in km²

A catchment is the area that drains toward a point. The coefficient represents the fraction of rainfall that becomes runoff; paved urban surfaces generally have higher coefficients than permeable land.

The configurable coefficients in `hydrology/config.py` are assumptions, not measurements for this study area. They should be checked against an appropriate published engineering reference and updated when land-cover information is available.

The Rational Method is most appropriate as a simplified estimate for relatively small catchments with reasonably uniform rainfall. It does not represent detailed rainfall variation, storage, complex urban drainage, or river interactions. Design peak flow also depends on rainfall intensity over a duration related to the catchment's time of concentration.

Because no validated catchment area is configured, runoff records should have a null runoff rate and a missing-area status. This is intentional; do not replace the missing area with the study-grid area.

## Drainage model

The drainage model uses configurable capacities in `hydrology/config.py` and the configured one-way connections between them. The current topology and capacities are **simulated assumptions only**. They do not represent actual Vadodara municipal pipes, inlets, or outfalls.

The simplified model treats the components as a series. Its effective capacity is limited by the component with the lowest configured capacity. Records indicate whether the simulated capacity is exceeded. Obtain verified drainage-network layout and capacity data before presenting results as real infrastructure information.

## Water accumulation

For each timestep, the simulator applies a water balance:

```text
change in stored volume = incoming runoff volume - drainage volume - other loss volume
incoming runoff volume = runoff rate × timestep
```

It tracks estimated stored **volume in m³** and prevents drainage or losses from removing more water than is available. The default initial storage, timestep, additional loss rate, and accumulation thresholds are configurable in `hydrology/config.py`.

Additional losses default to zero because the runoff coefficient already accounts for initial surface losses; applying another assumed infiltration loss without evidence could double-count losses. If an input interval is missing, the simulator marks accumulation as unknown rather than silently treating missing runoff as zero.

Accumulation categories are configurable volume screening bands. They are not validated flood-warning thresholds. The module does **not** calculate flood depth: converting volume to depth requires a defensible inundated area and spatial method.

## JSON outputs

Each processed file contains a `metadata` object and a `records` array.

- **`rainfall.json`**: location ID, coordinates, local timestamp, accumulated precipitation, interval-average intensity, data type, source, and retrieval time.
- **`runoff.json`**: location ID, timestamp, catchment area, runoff coefficient, rainfall intensity, runoff rate, and calculation status. It preserves rainfall provenance where available.
- **`drainage.json`**: simulated components and connections, plus per-timestamp runoff, network capacity, estimated outflow, bottleneck, and capacity status.
- **`water_accumulation.json`**: per-timestamp runoff, drainage outflow, previous and estimated stored volume, change in storage, risk category, and data status.

Physical quantities use explicit units in their field names. Missing values are JSON `null`; they must not be replaced with fabricated measurements.

## Quick calculation check

This check uses a hypothetical 2 km² area only to test the arithmetic. It is **not** a measured catchment area:

```powershell
python -c "from hydrology.simulation.runoff_calculator import calculate_runoff; r=calculate_runoff('TEST_ONLY','2026-12-23T10:00:00+05:30',10.0,2.0,0.7); assert r['runoff_m3_per_second']==3.892; print(r)"
```

## Limitations and next steps

- Confirm the shared `location_id` with the team.
- Obtain validated catchment boundaries and areas before calculating real runoff rates.
- Verify that the weather-model grid point represents the study area.
- Replace simulated drainage assumptions only when reliable drainage data is available.
- Treat low-lying GIS clusters as unverified terrain indicators, not confirmed flood locations.
- Do not report simulated storage volume as observed water or flood depth.
- Coordinate shared input/output contract changes with the backend, AI, and frontend members.