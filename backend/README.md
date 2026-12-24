# HydroCast Backend

FastAPI backend for serving HydroCast GIS and hydrology outputs and calculating
shortest-distance routes over the GIS road network.

## Requirements

- Python 3.10 or newer
- PowerShell on Windows

## Install

From the HydroCast repository root:

```powershell
cd HydroCast\backend
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt