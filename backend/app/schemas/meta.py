from pydantic import BaseModel


class RequiredColumnInfo(BaseModel):
    column: str
    meaning: str
    rule: str


class ColumnDetail(BaseModel):
    column: str
    label: str
    meaning: str
    kind: str  # pengenal | angka | kategori
    actionable: bool = False
    values_hint: str | None = None


class OptionalGroup(BaseModel):
    title: str
    columns: list[str]
    details: list[ColumnDetail] = []


class DomainInfo(BaseModel):
    key: str
    title: str
    columns: list[str]
    details: list[ColumnDetail] = []
    optional_groups: list[OptionalGroup] = []


class DataFormat(BaseModel):
    required_columns: list[RequiredColumnInfo]
    headers: list[str]
    domains: list[DomainInfo]
    categories: dict
    column_details: dict[str, ColumnDetail] = {}
