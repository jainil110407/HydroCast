from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.flood_risk import router as flood_risk_router
from app.api.gis import router as gis_router
from app.api.hydrology import router as hydrology_router
from app.api.rainfall import router as rainfall_router
from app.api.routes import router as routes_router
from app.config import (
    APP_NAME,
    APP_VERSION,
    CORS_ORIGINS,
    ENVIRONMENT,
)


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(rainfall_router)
app.include_router(hydrology_router)
app.include_router(gis_router)
app.include_router(flood_risk_router)
app.include_router(routes_router)


@app.get("/", tags=["Health"])
def health_check() -> dict:
    return {
        "status": "ok",
        "app": APP_NAME,
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
    }