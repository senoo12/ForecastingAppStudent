import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, get_db, require_role
from app.core.errors import ApiError, forbidden, not_found
from app.models.forecast import ForecastResult, ForecastRun
from app.models.forecast_model import ForecastModelMeta
from app.models.school import School
from app.models.student import StudentRecord
from app.models.user import User
from app.schemas.common import YearPoint, paginate
from app.schemas.forecast_run import (ForecastResultOut, ForecastRunDetailOut, ForecastRunOut,
                                      ForecastSummary, KemenForecastRequest, PreviewTrendResponse,
                                      RecommendationSet, SchoolForecastRequest, ShapExplanationOut,
                                      SimulationOptionsOut, SimulationRequest, SimulationResultOut)
from app.services import forecast_engine
from app.services.aggregate import national_year_profile, school_year_profile, yearly_series
from app.services import katalog
from app.services.recommendations import build_recommendations
from app.services.registry import registry
from app.services.scoring import category_for
from app.services.serialize import forecast_result_out, forecast_run_detail_out, forecast_run_out, is_stale
from app.services.simulation import build_simulation_options, run_simulation

router = APIRouter(tags=["Forecast"])


async def _records_by_school(db: AsyncSession, school_ids: list[uuid.UUID] | None = None):
    stmt = select(StudentRecord)
    if school_ids is not None:
        stmt = stmt.where(StudentRecord.school_id.in_(school_ids))
    rows = (await db.execute(stmt)).scalars().all()
    out: dict[uuid.UUID, list[StudentRecord]] = {}
    for r in rows:
        out.setdefault(r.school_id, []).append(r)
    return out


async def _load_run(db: AsyncSession, run_id: uuid.UUID, user: User) -> tuple[ForecastRun, ForecastModelMeta]:
    run = (
        await db.execute(
            select(ForecastRun).options(selectinload(ForecastRun.results)).where(ForecastRun.id == run_id)
        )
    ).scalar_one_or_none()
    if run is None:
        raise not_found()
    if user.role == "sekolah" and run.owner_school_id != user.school_id:
        raise forbidden()
    model_meta = await db.get(ForecastModelMeta, run.model_id)
    return run, model_meta


async def _current_versions(db: AsyncSession, school_ids: list[uuid.UUID]) -> dict[str, int]:
    if not school_ids:
        return {}
    rows = (await db.execute(select(School.id, School.data_version).where(School.id.in_(school_ids)))).all()
    return {str(sid): version for sid, version in rows}


@router.post("/schools/me/forecasts", response_model=ForecastRunDetailOut, status_code=201)
async def run_school_forecast(
    payload: SchoolForecastRequest,
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    model_meta = await db.get(ForecastModelMeta, payload.model_id)
    if model_meta is None:
        raise ApiError(422, "model_unavailable", "Model tidak dikenal.")
    school = await db.get(School, user.school_id)
    records = (await db.execute(select(StudentRecord).where(StudentRecord.school_id == school.id))).scalars().all()

    result, warnings = forecast_engine.build_result_for_school(records, model_meta, school)

    run = forecast_engine.make_run(
        scope="school", model_meta=model_meta, owner_school_id=school.id, created_by=user.id,
        target_year=result.target_year, source_rows=len(records), warnings=warnings,
        data_versions={str(school.id): school.data_version},
    )
    result.run_id = run.id
    db.add(run)
    db.add(result)
    await db.commit()

    return forecast_run_detail_out(run, model_meta, [forecast_result_out(result, school)],
                                   school_count=1, stale=False)


@router.get("/schools/me/forecasts")
async def list_school_forecasts(
    page: int = Query(default=1, ge=1), per_page: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(ForecastRun).where(ForecastRun.owner_school_id == user.school_id)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.order_by(ForecastRun.created_at.desc()).offset((page - 1) * per_page).limit(per_page))
    ).scalars().all()

    versions = await _current_versions(db, [user.school_id])
    data = []
    for run in rows:
        model_meta = await db.get(ForecastModelMeta, run.model_id)
        data.append(ForecastRunOut(**forecast_run_out(run, model_meta, school_count=1,
                                                      stale=is_stale(run, versions))))
    return paginate(data, page, per_page, total)


@router.post("/forecasts", response_model=ForecastRunDetailOut, status_code=201)
async def run_kemen_forecast(
    payload: KemenForecastRequest,
    user: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    model_meta = await db.get(ForecastModelMeta, payload.model_id)
    if model_meta is None:
        raise ApiError(422, "model_unavailable", "Model tidak dikenal.")

    if payload.scope == "national":
        records_by_school = await _records_by_school(db)
        result, warnings, source_rows = forecast_engine.build_result_for_national(records_by_school, model_meta)
        results, school_count = [result], len(records_by_school)
        data_versions = await _current_versions(db, list(records_by_school.keys()))
    else:
        if not payload.school_ids:
            raise ApiError(422, "validation_error", "school_ids wajib diisi bila scope=schools.",
                           {"field": "school_ids"})
        schools = (await db.execute(select(School).where(School.id.in_(payload.school_ids)))).scalars().all()
        if len(schools) != len(set(payload.school_ids)):
            raise not_found("Salah satu school_ids tidak ditemukan.")
        records_by_school = await _records_by_school(db, payload.school_ids)
        results, warnings = [], []
        for school in schools:
            try:
                result, w = forecast_engine.build_result_for_school(
                    records_by_school.get(school.id, []), model_meta, school)
            except ApiError as e:
                if e.code == "no_data":
                    continue  # sekolah ini belum punya data, lewati tapi tetap proses sekolah lain
                raise
            results.append(result)
            warnings.extend(w)
        if not results:
            raise ApiError(422, "no_data", "Tidak ada sekolah terpilih yang punya data.")
        warnings = sorted(set(warnings))
        source_rows = sum(len(r) for r in records_by_school.values())
        school_count = len(results)
        data_versions = await _current_versions(db, [r.school_id for r in results])

    target_year = max(r.target_year for r in results)
    run = forecast_engine.make_run(
        scope=payload.scope, model_meta=model_meta, owner_school_id=None, created_by=user.id,
        target_year=target_year, source_rows=source_rows, warnings=warnings, data_versions=data_versions,
    )
    db.add(run)
    schools_by_id = {s.id: s for s in (await db.execute(
        select(School).options(selectinload(School.province)).where(School.id.in_(
            [r.school_id for r in results if r.school_id is not None]))
    )).scalars().all()}
    results_out = []
    for result in results:
        result.run_id = run.id
        db.add(result)
        results_out.append(forecast_result_out(result, schools_by_id.get(result.school_id)))
    await db.commit()

    return forecast_run_detail_out(run, model_meta, results_out, school_count=school_count, stale=False)


@router.get("/forecasts")
async def list_kemen_forecasts(
    scope: str | None = Query(default=None, pattern="^(national|schools)$"),
    page: int = Query(default=1, ge=1), per_page: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(ForecastRun).where(ForecastRun.scope.in_([scope] if scope else ["national", "schools"]))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.order_by(ForecastRun.created_at.desc()).offset((page - 1) * per_page).limit(per_page))
    ).scalars().all()

    data = []
    for run in rows:
        model_meta = await db.get(ForecastModelMeta, run.model_id)
        versions = await _current_versions(db, [uuid.UUID(sid) for sid in (run.data_versions or {})])
        school_count = len(run.data_versions or {}) or None
        data.append(ForecastRunOut(**forecast_run_out(run, model_meta, school_count=school_count,
                                                      stale=is_stale(run, versions))))
    return paginate(data, page, per_page, total)


@router.get("/forecasts/preview-trend", response_model=PreviewTrendResponse)
async def preview_trend(
    scope: str = Query(pattern="^(national|schools)$"),
    school_ids: list[uuid.UUID] | None = Query(default=None),
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    if scope == "schools":
        if not school_ids:
            raise ApiError(422, "validation_error", "school_ids wajib diisi bila scope=schools.",
                           {"field": "school_ids"})
        schools = (await db.execute(
            select(School).options(selectinload(School.province)).where(School.id.in_(school_ids))
        )).scalars().all()
        records_by_school = await _records_by_school(db, school_ids)
        series = [
            {"school": {"id": s.id, "npsn": s.npsn, "name": s.name,
                       "province": s.province.name if s.province else None},
             "years": yearly_series(records_by_school.get(s.id, []))}
            for s in schools
        ]
        return PreviewTrendResponse(scope=scope, school_count=len(schools), series=series)

    records_by_school = await _records_by_school(db)
    per_year_school_profiles: dict[int, list[dict]] = {}
    for rows in records_by_school.values():
        by_year: dict[int, list[StudentRecord]] = {}
        for r in rows:
            by_year.setdefault(r.tahun, []).append(r)
        for year, recs in by_year.items():
            per_year_school_profiles.setdefault(year, []).append(school_year_profile(recs))
    years = []
    for year, profiles in sorted(per_year_school_profiles.items()):
        nat = national_year_profile(profiles)
        years.append({"year": year, "lit": round(nat["lit"], 4), "num": round(nat["num"], 4), "n": len(profiles)})
    return PreviewTrendResponse(scope=scope, school_count=len(records_by_school),
                                series=[{"school": None, "years": years}])


@router.get("/forecasts/{run_id}", response_model=ForecastRunDetailOut)
async def get_forecast_run(run_id: uuid.UUID, user: User = Depends(get_current_user),
                            db: AsyncSession = Depends(get_db)):
    run, model_meta = await _load_run(db, run_id, user)
    school_ids = [r.school_id for r in run.results if r.school_id is not None]
    schools_by_id = {s.id: s for s in (await db.execute(
        select(School).options(selectinload(School.province)).where(School.id.in_(school_ids))
    )).scalars().all()} if school_ids else {}
    versions = await _current_versions(db, school_ids or [uuid.UUID(sid) for sid in (run.data_versions or {})])
    results_out = [forecast_result_out(r, schools_by_id.get(r.school_id)) for r in run.results]
    school_count = len(run.results) if run.scope != "school" else 1
    return forecast_run_detail_out(run, model_meta, results_out, school_count=school_count,
                                   stale=is_stale(run, versions))


@router.delete("/forecasts/{run_id}", status_code=204)
async def delete_forecast_run(run_id: uuid.UUID, user: User = Depends(get_current_user),
                               db: AsyncSession = Depends(get_db)):
    run, _ = await _load_run(db, run_id, user)
    await db.delete(run)
    await db.commit()


async def _load_result(db: AsyncSession, run_id: uuid.UUID, result_id: uuid.UUID,
                        user: User) -> ForecastResult:
    run, _ = await _load_run(db, run_id, user)
    result = next((r for r in run.results if r.id == result_id), None)
    if result is None:
        raise not_found()
    return result


@router.get("/forecasts/{run_id}/results/{result_id}", response_model=ForecastResultOut)
async def get_forecast_result(run_id: uuid.UUID, result_id: uuid.UUID,
                               user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await _load_result(db, run_id, result_id, user)
    school = None
    if result.school_id is not None:
        school = (await db.execute(
            select(School).options(selectinload(School.province)).where(School.id == result.school_id)
        )).scalar_one_or_none()
    return forecast_result_out(result, school)


@router.get("/forecasts/{run_id}/results/{result_id}/shap")
async def get_forecast_shap(run_id: uuid.UUID, result_id: uuid.UUID, top: int = Query(default=8, ge=1, le=30),
                             user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await _load_result(db, run_id, result_id, user)
    run, model_meta = await _load_run(db, run_id, user)
    shap = registry.explain(model_meta.key, result.feature_row, top=top) if model_meta.key in registry.models \
        else result.shap
    medians = _medians(model_meta.key)
    return {
        "lit": ShapExplanationOut(**_enrich_shap(shap["lit"], result.feature_row, medians)),
        "num": ShapExplanationOut(**_enrich_shap(shap["num"], result.feature_row, medians)),
    }


def _medians(model_key: str) -> dict | None:
    """Nilai tengah tiap fitur numerik pada data latih (pembanding angka untuk tampilan awam)."""
    m = registry.models.get(model_key)
    if m is None or not hasattr(m.prep, "med"):
        return None
    return {k: float(v) for k, v in m.prep.med.to_dict().items()}


def _enrich_shap(expl: dict, row: dict, medians: dict | None) -> dict:
    """Tambahkan label awam, kelompok, nilai, dan posisi terhadap nilai tengah ke tiap item SHAP."""
    items = []
    for it in expl["items"]:
        f = it["feature"]
        e = katalog.info(f)
        raw = (row or {}).get(f)
        tengah = medians.get(f) if medians else None
        numerik = isinstance(raw, (int, float))
        items.append({
            **it, "label": katalog.label(f), "kelompok": katalog.TEMA[e["tema"]]["ringkas"] if e else None,
            "nilai": katalog.arti_nilai(f, raw),
            "pembanding": katalog.arti_nilai(f, tengah) if numerik else None,
            "posisi": katalog.posisi(raw, tengah) if numerik else None,
            "dapat_diubah_sekolah": bool(e and e["ubah"]),
        })
    return {**expl, "items": items}


@router.get("/forecasts/{run_id}/results/{result_id}/recommendations", response_model=RecommendationSet)
async def get_forecast_recommendations(run_id: uuid.UUID, result_id: uuid.UUID,
                                        user: User = Depends(get_current_user),
                                        db: AsyncSession = Depends(get_db)):
    result = await _load_result(db, run_id, result_id, user)
    _, model_meta = await _load_run(db, run_id, user)
    # ambil 40 kontribusi teratas (bukan 8) supaya pengelompokan tema punya cukup bahan
    explanation = registry.explain(model_meta.key, result.feature_row, top=40) \
        if model_meta.key in registry.models else None
    return build_recommendations(result, explanation, _medians(model_meta.key))


@router.get("/forecasts/{run_id}/results/{result_id}/simulation-options", response_model=SimulationOptionsOut)
async def get_simulation_options(
    run_id: uuid.UUID,
    result_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await _load_result(db, run_id, result_id, user)
    _, model_meta = await _load_run(db, run_id, user)
    return build_simulation_options(result, model_meta)


@router.post("/forecasts/{run_id}/results/{result_id}/simulate", response_model=SimulationResultOut)
async def simulate_forecast_result(
    run_id: uuid.UUID,
    result_id: uuid.UUID,
    payload: SimulationRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await _load_result(db, run_id, result_id, user)
    _, model_meta = await _load_run(db, run_id, user)
    return run_simulation(result, model_meta, payload.overrides)


@router.get("/forecasts/{run_id}/summary", response_model=ForecastSummary)
async def get_forecast_summary(run_id: uuid.UUID, user: User = Depends(require_role("kemendikbud")),
                                db: AsyncSession = Depends(get_db)):
    run, _ = await _load_run(db, run_id, user)
    if run.scope not in ("schools", "national"):
        raise not_found()
    school_ids = [r.school_id for r in run.results if r.school_id is not None]
    schools_by_id = {s.id: s for s in (await db.execute(
        select(School).options(selectinload(School.province)).where(School.id.in_(school_ids))
    )).scalars().all()} if school_ids else {}

    up_count = sum(1 for r in run.results if r.trend == "naik")
    down_count = len(run.results) - up_count
    cat_counts: dict[str, int] = {}
    for r in run.results:
        cat_counts[r.overall_category] = cat_counts.get(r.overall_category, 0) + 1
    total = len(run.results) or 1
    distribution = [{"category": c, "percent": round(n / total * 100)} for c, n in cat_counts.items()]

    rows = []
    for r in run.results:
        school = schools_by_id.get(r.school_id)
        rows.append({
            "result_id": r.id,
            "school": {"id": school.id, "npsn": school.npsn, "name": school.name,
                       "province": school.province.name if school and school.province else None}
            if school else {"id": r.id, "npsn": None, "name": r.label, "province": None},
            "last_year": r.last_year, "lit_last": r.lit_last, "lit_predicted": r.lit_predicted,
            "num_last": r.num_last, "num_predicted": r.num_predicted,
            "category": r.overall_category, "trend": r.trend,
        })

    return ForecastSummary(school_count=len(run.results), up_count=up_count, down_count=down_count,
                           distribution=distribution, rows=rows)
