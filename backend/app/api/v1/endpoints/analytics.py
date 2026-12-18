from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_role
from app.core.cache import ttl_cache
from app.core.config import settings
from app.core.errors import ApiError, not_found
from app.models.forecast import ForecastResult, ForecastRun
from app.models.forecast_model import ForecastModelMeta
from app.models.school import Province, School
from app.models.student import StudentRecord
from app.models.user import User
from app.schemas.analytics import Distribution, NationalRecommendationOut, Overview, ProvinceScore
from app.services import forecast_engine
from app.services.recommendations import build_national_recommendations
from app.services.registry import registry
from app.services.scoring import category_for

router = APIRouter(tags=["Analisis wilayah"])


async def _ensure_forecasts(db: AsyncSession, province_id: int | None = None) -> None:
    """Sekolah yang belum pernah di-forecast, atau datanya sudah berubah sejak forecast
    terakhir (data_version beda dari yang tercatat di run), otomatis di-forecast di sini
    memakai model default aplikasi (E_sel, lihat Settings.default_model_id). Jadi
    /analytics/* (termasuk peta wilayah) selalu punya data tanpa perlu menjalankan forecast
    manual dulu lewat /forecasts."""
    stmt = select(School)
    if province_id is not None:
        stmt = stmt.where(School.province_id == province_id)
    schools = (await db.execute(stmt)).scalars().all()
    if not schools:
        return
    school_ids = [s.id for s in schools]

    rows = (await db.execute(
        select(ForecastResult.school_id, ForecastRun.data_versions, ForecastRun.created_at)
        .join(ForecastRun, ForecastResult.run_id == ForecastRun.id)
        .where(ForecastResult.school_id.in_(school_ids))
    )).all()
    latest_created: dict = {}
    version_at_run: dict = {}
    for school_id, data_versions, created_at in rows:
        if school_id not in latest_created or created_at > latest_created[school_id]:
            latest_created[school_id] = created_at
            version_at_run[school_id] = (data_versions or {}).get(str(school_id))

    to_forecast = [s for s in schools if version_at_run.get(s.id) != s.data_version]
    if not to_forecast:
        return

    model_meta = (await db.execute(
        select(ForecastModelMeta).where(ForecastModelMeta.key == settings.default_model_id)
    )).scalar_one_or_none()
    if model_meta is None or model_meta.key not in registry.models:
        return  # model default belum siap di server; biarkan kosong sampai siap

    records_rows = (await db.execute(
        select(StudentRecord).where(StudentRecord.school_id.in_([s.id for s in to_forecast]))
    )).scalars().all()
    records_by_school: dict = {}
    for r in records_rows:
        records_by_school.setdefault(r.school_id, []).append(r)

    results = []
    for school in to_forecast:
        records = records_by_school.get(school.id, [])
        if not records:
            continue
        try:
            result, warnings = forecast_engine.build_result_for_school(records, model_meta, school)
        except ApiError:
            continue
        results.append((result, school, warnings))
    if not results:
        return

    run = forecast_engine.make_run(
        scope="schools", model_meta=model_meta, owner_school_id=None, created_by=None,
        target_year=max(result.target_year for result, _, _ in results),
        source_rows=sum(len(records_by_school.get(school.id, [])) for _, school, _ in results),
        warnings=sorted({w for _, _, warnings in results for w in warnings}),
        data_versions={str(school.id): school.data_version for _, school, _ in results},
    )
    db.add(run)
    for result, _, _ in results:
        result.run_id = run.id
        db.add(result)
    await db.commit()


async def _latest_results(db: AsyncSession, year: int | None, province_id: int | None):
    """Satu ForecastResult (yang terbaru) per sekolah, untuk tahun prediksi tertentu."""
    if year is None:
        # Tahun prediksi yang dipakai paling banyak sekolah (bukan MAX): sekolah yang baru
        # dites manual bisa punya target_year lebih baru dari hasil seed massal, dan kalau
        # dipilih pakai MAX maka hampir semua sekolah lain (tahun yang berbeda) tersingkir
        # dari /analytics/* (termasuk peta wilayah) walau datanya ada.
        year = (await db.execute(
            select(ForecastResult.target_year)
            .where(ForecastResult.school_id.isnot(None))
            .group_by(ForecastResult.target_year)
            .order_by(func.count().desc())
            .limit(1)
        )).scalar_one_or_none()
    if year is None:
        return [], []

    stmt = (
        select(ForecastResult, ForecastRun.created_at, School)
        .join(ForecastRun, ForecastResult.run_id == ForecastRun.id)
        .join(School, ForecastResult.school_id == School.id)
        .where(ForecastResult.school_id.isnot(None), ForecastResult.target_year == year)
    )
    if province_id is not None:
        stmt = stmt.where(School.province_id == province_id)

    latest: dict = {}
    for result, created_at, school in (await db.execute(stmt)).all():
        cur = latest.get(result.school_id)
        if cur is None or created_at > cur[1]:
            latest[result.school_id] = (result, created_at, school)
    results = [v[0] for v in latest.values()]
    schools = [v[2] for v in latest.values()]
    return results, schools


def _target_value(result: ForecastResult, target: str) -> tuple[float, float, str]:
    if target == "lit":
        return result.lit_last, result.lit_predicted, result.lit_category
    return result.num_last, result.num_predicted, result.num_category


@router.get("/analytics/overview", response_model=Overview)
@ttl_cache(seconds=60, key_params=("target", "year"))
async def overview(
    target: str = Query(pattern="^(lit|num)$"),
    year: int | None = Query(default=None),
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    total_schools = (await db.execute(select(func.count()).select_from(School))).scalar_one()
    await _ensure_forecasts(db)
    results, _ = await _latest_results(db, year, province_id=None)
    if not results:
        return Overview(year=year, total_schools=total_schools, stable_or_up_percent=0,
                        declining_percent=0, special_attention_percent=0)

    n = len(results)
    up = sum(1 for r in results if _target_value(r, target)[1] >= _target_value(r, target)[0])
    special = sum(1 for r in results if _target_value(r, target)[2] == "perlu_perhatian")
    resolved_year = year or results[0].target_year
    return Overview(
        year=resolved_year, total_schools=total_schools,
        stable_or_up_percent=round(up / n * 100, 1), declining_percent=round((n - up) / n * 100, 1),
        special_attention_percent=round(special / n * 100, 1),
    )


@router.get("/analytics/distribution", response_model=Distribution)
@ttl_cache(seconds=60, key_params=("target", "year", "province_id"))
async def distribution(
    target: str = Query(pattern="^(lit|num)$"),
    year: int | None = Query(default=None),
    province_id: int | None = Query(default=None),
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    await _ensure_forecasts(db, province_id)
    results, _ = await _latest_results(db, year, province_id)
    resolved_year = year or (results[0].target_year if results else None)
    counts: dict[str, int] = {}
    for r in results:
        _, _, category = _target_value(r, target)
        counts[category] = counts.get(category, 0) + 1
    total = len(results) or 1
    buckets = [{"category": c, "count": n, "percent": round(n / total * 100)} for c, n in counts.items()]
    return Distribution(target=target, year=resolved_year, buckets=buckets)


def _province_score(results: list[ForecastResult], schools: list[School], target: str | None,
                     year: int | None, province: Province) -> ProvinceScore:
    if target is None:
        scores = [(_target_value(r, "lit")[1] + _target_value(r, "num")[1]) / 2 for r in results]
    else:
        scores = [_target_value(r, target)[1] for r in results]
    score = round(sum(scores) / len(scores), 2) if scores else 0.0
    category = category_for(score) if scores else "perlu_perhatian"

    counts: dict[str, int] = {}
    for s in scores:
        c = category_for(s)
        counts[c] = counts.get(c, 0) + 1
    total = len(scores) or 1
    dist = [{"category": c, "percent": round(n / total * 100)} for c, n in counts.items()]

    return ProvinceScore(province=province, target=target, year=year, score=score, category=category,
                         school_count=len(schools), distribution=dist)


@router.get("/analytics/provinces", response_model=list[ProvinceScore])
@ttl_cache(seconds=60, key_params=("target", "year", "limit"))
async def provinces_score(
    target: str = Query(pattern="^(lit|num)$"),
    year: int | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=40),
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    await _ensure_forecasts(db)
    results, schools = await _latest_results(db, year, province_id=None)
    resolved_year = year or (results[0].target_year if results else None)
    provinces = (await db.execute(select(Province))).scalars().all()

    by_province: dict[int, list] = {}
    for r, s in zip(results, schools):
        if s.province_id is not None:
            by_province.setdefault(s.province_id, []).append((r, s))

    out = []
    for province in provinces:
        pairs = by_province.get(province.id, [])
        if not pairs:
            continue
        out.append(_province_score([p[0] for p in pairs], [p[1] for p in pairs], target, resolved_year, province))
    out.sort(key=lambda p: p.score, reverse=True)
    return out[:limit] if limit else out


@router.get("/analytics/provinces/{province_id}", response_model=ProvinceScore)
@ttl_cache(seconds=60, key_params=("province_id", "target", "year"))
async def province_score_detail(
    province_id: int,
    target: str = Query(pattern="^(lit|num)$"),
    year: int | None = Query(default=None),
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    province = await db.get(Province, province_id)
    if province is None:
        raise not_found()
    await _ensure_forecasts(db, province_id)
    results, schools = await _latest_results(db, year, province_id=province_id)
    resolved_year = year or (results[0].target_year if results else None)
    return _province_score(results, schools, target, resolved_year, province)


@router.get("/analytics/recommendations", response_model=NationalRecommendationOut)
@ttl_cache(seconds=60, key_params=("target", "province_id", "jenjang", "year"))
async def national_recommendations(
    target: str = Query(default="all", pattern="^(all|lit|num)$"),
    province_id: int | None = Query(default=None),
    jenjang: str | None = Query(default=None),
    year: int | None = Query(default=None),
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    province_name = None
    if province_id is not None:
        province = await db.get(Province, province_id)
        if province is None:
            raise not_found()
        province_name = province.name

    await _ensure_forecasts(db, province_id)
    results, schools = await _latest_results(db, year, province_id=province_id)

    provinces = (await db.execute(select(Province))).scalars().all()
    prov_by_id = {p.id: p.name for p in provinces}

    jenjang_norm = jenjang.strip().lower() if jenjang and jenjang.strip() else None
    pairs = []
    for res, school in zip(results, schools):
        if jenjang_norm and (school.jenjang or "").strip().lower() != jenjang_norm:
            continue
        pairs.append((res, school, prov_by_id.get(school.province_id)))

    resolved_year = year or (pairs[0][0].target_year if pairs else (results[0].target_year if results else None))
    return build_national_recommendations(
        pairs,
        target=target,
        year=resolved_year,
        province_name=province_name,
        jenjang=jenjang_norm,
    )
