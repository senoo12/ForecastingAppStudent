import uuid
from typing import Literal

from pydantic import BaseModel

from app.schemas.common import ProvinceOut, YearPoint


class SchoolOut(BaseModel):
    id: uuid.UUID
    npsn: str
    name: str
    jenjang: str | None = None
    status: str | None = None
    province: ProvinceOut | None = None
    region: str | None = None

    model_config = {"from_attributes": True}


class SchoolRef(BaseModel):
    id: uuid.UUID
    npsn: str | None = None
    name: str
    province: str | None = None


class LatestPrediction(BaseModel):
    score: float
    category: str
    target_year: int


class SchoolSummary(SchoolOut):
    latest_prediction: LatestPrediction | None = None


class SchoolDetail(SchoolOut):
    latest_forecast: dict | None = None  # ForecastResult, diisi oleh service (hindari import siklik)
    history: list[YearPoint] = []


class SchoolDashboard(BaseModel):
    student_count: int
    first_year: int | None = None
    last_year: int | None = None
    last_lit: float | None = None
    last_num: float | None = None
    years: list[YearPoint] = []
    warnings: list[Literal["short_history"]] = []
    forecast: dict | None = None  # ForecastRunDetail, diisi oleh service
