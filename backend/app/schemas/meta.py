from pydantic import BaseModel


class RequiredColumnInfo(BaseModel):
    column: str
    meaning: str
    rule: str


class OptionalGroup(BaseModel):
    title: str
    columns: list[str]


class DomainInfo(BaseModel):
    key: str
    title: str
    columns: list[str]
    optional_groups: list[OptionalGroup] = []


class DataFormat(BaseModel):
    required_columns: list[RequiredColumnInfo]
    headers: list[str]
    domains: list[DomainInfo]
    categories: dict
