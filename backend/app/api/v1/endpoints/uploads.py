import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_role
from app.core.config import settings
from app.core.errors import ApiError, not_found
from app.models.school import School
from app.models.student import StudentRecord
from app.models.upload import UploadLog, UploadStaging
from app.models.user import User
from app.schemas.common import paginate
from app.schemas.upload import UploadLogOut, UploadValidation
from app.services.csv_upload import check_header, parse_csv, validate_rows

router = APIRouter(tags=["Unggah data"])


@router.post("/schools/me/uploads/validate", response_model=UploadValidation)
async def validate_upload(
    request: Request,
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    """Menerima multipart/form-data (field `mode` + `file`) atau application/json
    (field `mode` + `csv_text`), sesuai dua variant requestBody di educast-openapi.yaml."""
    content_type = request.headers.get("content-type", "")
    mode = None
    source_name = None
    text = None

    if content_type.startswith("multipart/form-data"):
        form = await request.form()
        mode = form.get("mode")
        source_name = form.get("source_name")
        file = form.get("file")
        if file is not None:
            text = (await file.read()).decode("utf-8-sig", errors="replace")
            source_name = source_name or file.filename
    else:
        body = await request.json()
        mode = body.get("mode")
        source_name = body.get("source_name")
        text = body.get("csv_text")

    if mode is None:
        raise ApiError(422, "validation_error", "Field mode wajib diisi.")
    if mode not in ("tambah", "ganti"):
        raise ApiError(422, "validation_error", "mode harus 'tambah' atau 'ganti'.")
    if text is None:
        raise ApiError(422, "empty_file", "Belum ada data. Pilih file atau tempel isi CSV.")
    name = source_name or "CSV ditempel"

    header, rows = parse_csv(text)
    check_header(header)

    school = await db.get(School, user.school_id)
    existing_kd_siswa: set[str] = set()
    if mode == "tambah":
        existing = (
            await db.execute(select(StudentRecord.kd_siswa).where(StudentRecord.school_id == school.id))
        ).scalars().all()
        existing_kd_siswa = set(existing)

    valid_rows, rejections = validate_rows(
        header, rows, mode=mode, school_npsn=school.npsn, existing_kd_siswa=existing_kd_siswa,
    )

    existing_rows_replaced = None
    if mode == "ganti":
        existing_rows_replaced = (
            await db.execute(select(StudentRecord.id).where(StudentRecord.school_id == school.id))
        ).scalars().all()
        existing_rows_replaced = len(existing_rows_replaced)

    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.upload_validation_ttl_seconds)
    staging = UploadStaging(
        id=uuid.uuid4(), school_id=school.id, mode=mode, source_name=name,
        rows=valid_rows, rejections=rejections, total_rows=len(rows),
        existing_rows_replaced=existing_rows_replaced or 0,
        school_data_version=school.data_version, expires_at=expires_at,
    )
    db.add(staging)
    await db.commit()

    return UploadValidation(
        upload_id=staging.id, mode=mode, source_name=name, total_rows=len(rows),
        valid_rows=len(valid_rows), rejected_rows=len(rejections),
        existing_rows_replaced=existing_rows_replaced,
        rejections=rejections[:100], expires_at=expires_at,
    )


@router.post("/schools/me/uploads/{upload_id}/commit", response_model=UploadLogOut, status_code=201)
async def commit_upload(
    upload_id: uuid.UUID,
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    staging = await db.get(UploadStaging, upload_id)
    if staging is None or staging.school_id != user.school_id:
        raise not_found()
    if staging.committed or staging.expires_at < datetime.now(timezone.utc):
        raise ApiError(410, "upload_expired", "upload_id sudah kedaluwarsa atau sudah diterapkan.")

    school = await db.get(School, user.school_id)
    if school.data_version != staging.school_data_version:
        raise ApiError(409, "data_changed", "Data sekolah berubah sejak pemeriksaan. Periksa ulang file.")
    if not staging.rows:
        raise ApiError(409, "no_valid_rows", "Tidak ada baris valid, data tidak diubah.")

    if staging.mode == "ganti":
        await db.execute(StudentRecord.__table__.delete().where(StudentRecord.school_id == school.id))

    for row in staging.rows:
        db.add(StudentRecord(
            id=uuid.uuid4(), school_id=school.id, kd_siswa=row["kd_siswa"], tahun=row["tahun"],
            lit=row["lit"], num=row["num"], kd_sekolah=row["kd_sekolah"], extra=row["extra"],
        ))

    school.data_version += 1
    log = UploadLog(id=uuid.uuid4(), school_id=school.id, source=staging.source_name, mode=staging.mode,
                     rows_added=len(staging.rows), rows_rejected=len(staging.rejections))
    db.add(log)
    staging.committed = True
    await db.commit()
    return log


@router.delete("/schools/me/uploads/{upload_id}", status_code=204)
async def cancel_upload(
    upload_id: uuid.UUID,
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    staging = await db.get(UploadStaging, upload_id)
    if staging is None or staging.school_id != user.school_id:
        raise not_found()
    await db.delete(staging)
    await db.commit()


@router.get("/schools/me/uploads")
async def upload_history(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_role("sekolah")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(UploadLog).where(UploadLog.school_id == user.school_id)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.order_by(UploadLog.created_at.desc()).offset((page - 1) * per_page).limit(per_page))
    ).scalars().all()
    return paginate([UploadLogOut.model_validate(r) for r in rows], page, per_page, total)
