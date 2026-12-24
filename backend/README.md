# HydroCast Backend

FastAPI backend for serving HydroCast GIS and hydrology outputs and calculating
shortest-distance routes over the GIS road network.

## Requirements

- Python 3.10 or newer
- PowerShell on Windows

## Install

From the HydroCast repository root:

```powershell
cd backend
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API documentation is available at `http://127.0.0.1:8000/docs`.

## Test

```powershell
python -m pytest
```