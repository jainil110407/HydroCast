# HydroCast

HydroCast integrates rainfall, hydrology, GIS, flood-risk screening, and
shortest-distance route outputs in a FastAPI and React application.

## Local startup

Prerequisites:

- Python 3.10+
- Node.js 18+

Install backend dependencies:

```powershell
cd backend
python -m pip install -r requirements.txt
```

Install frontend dependencies:

```powershell
cd ..\frontend
npm install
```

From the repository root, start both services:

```powershell
.\start.ps1
```

Open `http://localhost:5173`. API documentation is at
`http://127.0.0.1:8000/docs`.

The frontend uses Vite's `/api` proxy during local development, so no frontend
environment variable is required. For a separately hosted API, set
`VITE_API_BASE_URL` (for example, `http://127.0.0.1:8000`) in a frontend
`.env.local` file.

## Validation

```powershell
cd backend
python -m pytest

cd ..\frontend
npm run build
```
