import uuid

from pydantic import BaseModel

from app.schemas.common import PageMeta


class StudentRecordRow(BaseModel):
    id: uuid.UUID
    kd_siswa: str
    tahun: int
    jenis_sek: str | None = None
    sts_sek: str | None = None
    lit: float
    num: float


class StudentRecordFull(BaseModel):
    id: uuid.UUID
    kd_siswa: str
    tahun: int
    lit: float
    num: float
    domain_a: dict = {}
    domain_b: dict = {}
    domain_c: dict = {}
    domain_d: dict = {}
    lain: dict = {}


class RecordSummaryYear(BaseModel):
    year: int
    students: int
    lit: float
    num: float


class RecordSummary(BaseModel):
    student_count: int
    years: list[RecordSummaryYear] = []


class DomainRecordItem(BaseModel):
    kd_siswa: str
    tahun: int
    values: dict


class DomainRecordPage(BaseModel):
    domain: str
    columns: list[str]
    data: list[DomainRecordItem]
    meta: PageMeta
