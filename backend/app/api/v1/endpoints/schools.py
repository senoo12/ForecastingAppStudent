import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db, require_role
from app.core.errors import not_found
from app.models.forecast import ForecastResult, ForecastRun
from app.models.forecast_model import ForecastModelMeta
from app.models.school import Province, School
from app.models.student import StudentRecord
from app.models.user import User
from app.schemas.common import YearPoint, paginate
from app.schemas.school import SchoolDashboard, SchoolDetail, SchoolOut, SchoolSummary
from app.services.aggregate import yearly_series
from app.services.serialize import forecast_result_out, forecast_run_detail_out

router = APIRouter(tags=["Sekolah"])


async def _latest_result_with_school(db: AsyncSession, school_id: uuid.UUID) -> ForecastResult | None:
    stmt = (
        select(ForecastResult)
        .join(ForecastRun, ForecastResult.run_id == ForecastRun.id)
        .options(selectinload(ForecastResult.run))
        .where(ForecastResult.school_id == school_id)
        .order_by(ForecastRun.created_at.desc())
        .limit(1)
    )
    result = (await db.execute(stmt)).scalar_one_or_none()
    return result


@router.get("/schools", tags=["Sekolah"])
async def search_schools(
    q: str | None = None,
    province_id: int | None = None,
    jenjang: str | None = Query(
        default=None,
        pattern="^(ma|paket c|pps ulya|sma|smag\\.k|smak|smk|smtk|smagk)$",
    ),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(School).options(selectinload(School.province))
    if q:
        stmt = stmt.outerjoin(Province, School.province_id == Province.id).where(
            or_(School.name.ilike(f"%{q}%"), School.npsn.ilike(f"%{q}%"), Province.name.ilike(f"%{q}%"))
        )
    if province_id is not None:
        stmt = stmt.where(School.province_id == province_id)
    if jenjang is not None:
        stmt = stmt.where(School.jenjang == jenjang)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (await db.execute(stmt.order_by(School.name).offset((page - 1) * per_page).limit(per_page))).scalars().all()

    data = []
    for school in rows:
        latest = await _latest_result_with_school(db, school.id)
        summary = SchoolOut.model_validate(school).model_dump()
        if latest is not None:
            score = (latest.lit_predicted + latest.num_predicted) / 2
            summary["latest_prediction"] = {
                "score": score, "category": latest.overall_category, "target_year": latest.target_year,
            }
        else:
            summary["latest_prediction"] = None
        data.append(SchoolSummary(**summary))

    return paginate(data, page, per_page, total)


@router.get("/schools/me", response_model=SchoolOut)
async def my_school(
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    school = (
        await db.execute(select(School).options(selectinload(School.province)).where(School.id == user.school_id))
    ).scalar_one_or_none()
    if school is None:
        raise not_found("Data sekolah tidak ditemukan.")
    return school


@router.get("/schools/me/dashboard", response_model=SchoolDashboard)
async def my_dashboard(
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    school = await db.get(School, user.school_id)
    if school is None:
        raise not_found("Data sekolah tidak ditemukan.")

    records = (
        await db.execute(select(StudentRecord).where(StudentRecord.school_id == school.id))
    ).scalars().all()
    student_count = len({r.kd_siswa for r in records})
    years = yearly_series(records)
    warnings = ["short_history"] if 0 < len({y["year"] for y in years}) < 3 else []

    forecast = None
    if records:
        latest = await _latest_result_with_school(db, school.id)
        if latest is not None and (latest.run.data_versions or {}).get(str(school.id)) == school.data_version:
            model_meta = await db.get(ForecastModelMeta, latest.run.model_id)
            forecast = forecast_run_detail_out(
                latest.run, model_meta, [forecast_result_out(latest, school)],
                school_count=1, stale=False,
            )

    return SchoolDashboard(
        student_count=student_count,
        first_year=years[0]["year"] if years else None,
        last_year=years[-1]["year"] if years else None,
        last_lit=years[-1]["lit"] if years else None,
        last_num=years[-1]["num"] if years else None,
        years=[YearPoint(**y) for y in years],
        warnings=warnings,
        forecast=forecast,
    )


@router.get("/schools/{school_id}", response_model=SchoolDetail)
async def get_school(
    school_id: uuid.UUID,
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    school = (
        await db.execute(select(School).options(selectinload(School.province)).where(School.id == school_id))
    ).scalar_one_or_none()
    if school is None:
        raise not_found()

    records = (await db.execute(select(StudentRecord).where(StudentRecord.school_id == school_id))).scalars().all()
    history = [YearPoint(**y) for y in yearly_series(records)]

    latest = await _latest_result_with_school(db, school_id)
    latest_forecast = forecast_result_out(latest, school) if latest else None

    detail = SchoolOut.model_validate(school).model_dump()
    detail["history"] = history
    detail["latest_forecast"] = latest_forecast
    return SchoolDetail(**detail)


@router.get("/schools/{school_id}/history")
async def school_history(
    school_id: uuid.UUID,
    _: User = Depends(require_role("kemendikbud")),
    db: AsyncSession = Depends(get_db),
):
    school = await db.get(School, school_id)
    if school is None:
        raise not_found()
    records = (await db.execute(select(StudentRecord).where(StudentRecord.school_id == school_id))).scalars().all()
    return {"years": yearly_series(records)}
