from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_registry
from app.core.cache import ttl_cache
from app.core.errors import not_found
from app.models.forecast_model import ForecastModelMeta
from app.models.user import User
from app.schemas.forecast import ModelInfo
from app.schemas.forecast_run import ForecastModelOut
from app.services.registry import ModelRegistry

router = APIRouter(tags=["Model"])


@router.get("/models", response_model=list[ForecastModelOut])
@ttl_cache(seconds=300)
async def list_models(_: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Daftar model forecast + nilai evaluasi (dropdown Model dan tabel di Tentang Model)."""
    rows = (await db.execute(select(ForecastModelMeta).order_by(ForecastModelMeta.id))).scalars().all()
    return [ForecastModelOut(id=r.id, name=r.name, metrics=r.metrics) for r in rows]


@router.get("/models/{model_id}", response_model=ForecastModelOut)
async def get_model(model_id: int, _: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    row = await db.get(ForecastModelMeta, model_id)
    if row is None:
        raise not_found()
    return ForecastModelOut(id=row.id, name=row.name, metrics=row.metrics)


# --- Endpoint non-spec untuk uji manual model ML mentah (bukan bagian educast-openapi.yaml) ---
ml_router = APIRouter(tags=["Model (uji manual)"])


@ml_router.get("/ml/models", response_model=list[ModelInfo])
def list_raw_models(reg: ModelRegistry = Depends(get_registry)):
    """Daftar model + definisi field form mentah, dipakai untuk uji coba langsung /ml/forecast/{model_id}."""
    return reg.list_info()
