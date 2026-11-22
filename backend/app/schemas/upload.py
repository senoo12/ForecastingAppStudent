import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class RowRejection(BaseModel):
    line: int
    kd_siswa: str
    code: Literal[
        "kd_siswa_empty", "kd_siswa_exists", "kd_siswa_duplicate_in_file", "year_invalid",
        "score_missing_or_not_number", "score_out_of_range", "school_code_mismatch",
        "category_invalid", "number_invalid",
    ]
    reason: str
    column: str | None = None
    value: str | None = None


class UploadValidation(BaseModel):
    upload_id: uuid.UUID
    mode: Literal["tambah", "ganti"]
    source_name: str | None = None
    total_rows: int
    valid_rows: int
    rejected_rows: int
    existing_rows_replaced: int | None = None
    rejections: list[RowRejection] = []
    expires_at: datetime


class UploadLogOut(BaseModel):
    id: uuid.UUID
    source: str | None = None
    mode: Literal["tambah", "ganti", "hapus"]
    rows_added: int
    rows_rejected: int
    created_at: datetime

    model_config = {"from_attributes": True}
