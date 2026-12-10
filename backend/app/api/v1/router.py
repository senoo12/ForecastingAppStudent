from fastapi import APIRouter

from app.api.v1.endpoints import (analytics, auth, forecast, forecast_runs, health, meta, models,
                                   records, schools, uploads)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(meta.router)
api_router.include_router(schools.router)
api_router.include_router(records.router)
api_router.include_router(uploads.router)
api_router.include_router(models.router)
api_router.include_router(models.ml_router)
api_router.include_router(forecast_runs.router)
api_router.include_router(analytics.router)
api_router.include_router(forecast.router)
