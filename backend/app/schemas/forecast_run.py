import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.common import YearPoint
from app.schemas.school import SchoolRef


class Metrics(BaseModel):
    smape: float
    mae: float
    rmse: float


class ForecastModelOut(BaseModel):
    id: int
    name: str
    metrics: dict


class ForecastModelRef(BaseModel):
    id: int
    name: str


class KemenForecastRequest(BaseModel):
    scope: Literal["national", "schools"]
    model_id: int
    school_ids: list[uuid.UUID] | None = None


class SchoolForecastRequest(BaseModel):
    model_id: int


class TargetPrediction(BaseModel):
    last: float
    predicted: float
    delta: float
    category: str


class ForecastResultOut(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    school: SchoolRef | None = None
    label: str
    last_year: int
    target_year: int
    lit: TargetPrediction
    num: TargetPrediction
    overall_category: str
    trend: Literal["naik", "turun"]
    focus_target: Literal["lit", "num"]
    history: list[YearPoint] = []


class ForecastRunOut(BaseModel):
    id: uuid.UUID
    scope: Literal["school", "national", "schools"]
    model: ForecastModelRef
    target_year: int
    school_count: int | None = None
    stale: bool = False
    created_at: datetime


class ForecastRunDetailOut(ForecastRunOut):
    warnings: list[Literal["short_history"]] = []
    source_rows: int | None = None
    results: list[ForecastResultOut]


class ShapItem(BaseModel):
    feature: str
    value: float


class ShapExplanationOut(BaseModel):
    target: Literal["lit", "num"]
    base_value: float
    prediction: float
    items: list[ShapItem]


class Recommendation(BaseModel):
    priority: Literal["tinggi", "sedang"]
    title: str
    description: str


class RecommendationSet(BaseModel):
    focus_target: Literal["lit", "num"]
    items: list[Recommendation]


class ForecastSummaryRow(BaseModel):
    result_id: uuid.UUID
    school: SchoolRef
    last_year: int
    lit_last: float
    lit_predicted: float
    num_last: float
    num_predicted: float
    category: str
    trend: Literal["naik", "turun"]


class ForecastSummaryBucket(BaseModel):
    category: str
    percent: int


class ForecastSummary(BaseModel):
    school_count: int
    up_count: int
    down_count: int
    distribution: list[ForecastSummaryBucket]
    rows: list[ForecastSummaryRow]


class PreviewTrendSeriesItem(BaseModel):
    school: SchoolRef | None = None
    years: list[YearPoint]


class PreviewTrendResponse(BaseModel):
    scope: Literal["national", "schools"]
    school_count: int
    series: list[PreviewTrendSeriesItem]
