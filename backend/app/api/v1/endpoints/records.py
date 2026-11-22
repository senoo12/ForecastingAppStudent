import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_role
from app.core.errors import ApiError, not_found
from app.models.domain_columns import (DOMAIN_A_COLUMNS, DOMAIN_B_COLUMNS, DOMAIN_C_COLUMNS,
                                        DOMAIN_COLUMN_MAP, DOMAIN_D_COLUMNS,
                                        DOMAIN_D_OPTIONAL_EXTRA_AN, DOMAIN_LAIN_COLUMNS)
from app.models.school import School
from app.models.student import StudentRecord
from app.models.upload import UploadLog
from app.models.user import User
from app.schemas.common import paginate
from app.schemas.student import (DomainRecordItem, DomainRecordPage, RecordSummary,
                                  RecordSummaryYear, StudentRecordFull, StudentRecordRow)

router = APIRouter(tags=["Data siswa"])


@router.get("/schools/me/records")
async def list_records(
    q: str | None = None,
    tahun: int | None = Query(default=None, ge=1000, le=9999),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(StudentRecord).where(StudentRecord.school_id == user.school_id)
    if q:
        stmt = stmt.where(StudentRecord.kd_siswa.ilike(f"%{q}%"))
    if tahun is not None:
        stmt = stmt.where(StudentRecord.tahun == tahun)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.order_by(StudentRecord.tahun.desc(), StudentRecord.kd_siswa)
                          .offset((page - 1) * per_page).limit(per_page))
    ).scalars().all()

    data = [
        StudentRecordRow(id=r.id, kd_siswa=r.kd_siswa, tahun=r.tahun, lit=r.lit, num=r.num,
                          jenis_sek=r.extra.get("jenis_sek"), sts_sek=r.extra.get("sts_sek"))
        for r in rows
    ]
    return paginate(data, page, per_page, total)


@router.delete("/schools/me/records")
async def delete_all_records(
    confirm: bool,
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    if not confirm:
        raise ApiError(400, "confirm_required", "Parameter confirm wajib diisi true.")
    result = await db.execute(delete(StudentRecord).where(StudentRecord.school_id == user.school_id))
    deleted_rows = result.rowcount or 0

    school = await db.get(School, user.school_id)
    school.data_version += 1
    db.add(UploadLog(school_id=user.school_id, source=None, mode="hapus",
                     rows_added=0, rows_rejected=0))
    await db.commit()
    return {"deleted_rows": deleted_rows}


@router.get("/schools/me/records/summary", response_model=RecordSummary)
async def records_summary(
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(StudentRecord).where(StudentRecord.school_id == user.school_id))).scalars().all()
    student_count = len({r.kd_siswa for r in rows})
    by_year: dict[int, list[StudentRecord]] = {}
    for r in rows:
        by_year.setdefault(r.tahun, []).append(r)
    years = [
        RecordSummaryYear(year=y, students=len(recs), lit=round(sum(r.lit for r in recs) / len(recs), 4),
                          num=round(sum(r.num for r in recs) / len(recs), 4))
        for y, recs in sorted(by_year.items())
    ]
    return RecordSummary(student_count=student_count, years=years)


@router.get("/schools/me/records/domains/{domain}", response_model=DomainRecordPage)
async def records_by_domain(
    domain: str,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=50, ge=1, le=200),
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    if domain not in DOMAIN_COLUMN_MAP:
        raise not_found("Domain tidak dikenal.")
    stmt = select(StudentRecord).where(StudentRecord.school_id == user.school_id)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.order_by(StudentRecord.kd_siswa).offset((page - 1) * per_page).limit(per_page))
    ).scalars().all()

    if domain == "wajib":
        columns = ["lit", "num"]
        items = [DomainRecordItem(kd_siswa=r.kd_siswa, tahun=r.tahun, values={"lit": r.lit, "num": r.num})
                 for r in rows]
    else:
        candidate_columns = DOMAIN_COLUMN_MAP[domain]
        present = sorted({c for r in rows for c in r.extra if c in candidate_columns})
        columns = present or [c for c in candidate_columns if c not in ("spab_1", "spab_2", "spab_3", "nkre")]
        items = [
            DomainRecordItem(kd_siswa=r.kd_siswa, tahun=r.tahun,
                              values={c: r.extra.get(c) for c in columns})
            for r in rows
        ]

    return DomainRecordPage(domain=domain, columns=columns, data=items,
                             meta={"page": page, "per_page": per_page, "total": total,
                                   "total_pages": max(1, (total + per_page - 1) // per_page)})


@router.get("/schools/me/records/{record_id}", response_model=StudentRecordFull)
async def record_detail(
    record_id: uuid.UUID,
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    record = await db.get(StudentRecord, record_id)
    if record is None or record.school_id != user.school_id:
        raise not_found()

    def pick(columns: list[str]) -> dict:
        return {c: record.extra.get(c) for c in columns if c in record.extra}

    return StudentRecordFull(
        id=record.id, kd_siswa=record.kd_siswa, tahun=record.tahun, lit=record.lit, num=record.num,
        domain_a=pick(DOMAIN_A_COLUMNS), domain_b=pick(DOMAIN_B_COLUMNS), domain_c=pick(DOMAIN_C_COLUMNS),
        domain_d=pick(DOMAIN_D_COLUMNS + DOMAIN_D_OPTIONAL_EXTRA_AN), lain=pick(DOMAIN_LAIN_COLUMNS),
    )
