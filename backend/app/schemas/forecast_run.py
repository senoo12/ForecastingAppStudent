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
    # tambahan untuk tampilan awam (opsional, agar klien lama tetap jalan)
    label: str | None = None
    kelompok: str | None = None
    nilai: str | None = None
    pembanding: str | None = None
    posisi: str | None = None
    dapat_diubah_sekolah: bool | None = None


class ShapExplanationOut(BaseModel):
    target: Literal["lit", "num"]
    base_value: float
    prediction: float
    items: list[ShapItem]


class RecommendationIndicator(BaseModel):
    kode: str
    label: str
    nilai: str | None = None
    pembanding: str | None = None
    posisi: str | None = None
    pengaruh: dict[str, float] = {}
    arah_belum_pasti: bool = False
    dapat_diubah_sekolah: bool = True


class RecommendationEvidence(BaseModel):
    nomor: int
    rujukan: str
    jenjang: str
    jenis: str
    kekuatan: str
    temuan: str


class Recommendation(BaseModel):
    priority: Literal["tinggi", "sedang", "rendah"]
    title: str
    description: str
    tema: str | None = None
    target: list[Literal["lit", "num"]] = []
    dampak: dict[str, float] = {}
    indikator: list[RecommendationIndicator] = []
    bukti: list[RecommendationEvidence] = []
    catatan: str = ""


class RecommendationStrength(BaseModel):
    title: str
    description: str
    tema: str | None = None


class RecommendationContext(BaseModel):
    label: str
    nilai: str | None = None
    kalimat: str


class MainFactor(BaseModel):
    kode: str
    label: str
    pengaruh: float
    dapat_diubah_sekolah: bool
    kalimat: str


class RecommendationSet(BaseModel):
    focus_target: Literal["lit", "num"]
    ringkasan: dict[str, str] = {}
    faktor_utama: dict[str, list[MainFactor]] = {}
    items: list[Recommendation]
    kekuatan: list[RecommendationStrength] = []
    konteks: list[RecommendationContext] = []
    catatan_umum: str = ""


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


class SimulationSnapshot(BaseModel):
    lit: TargetPrediction
    num: TargetPrediction
    overall_category: str
    trend: Literal["naik", "turun"]
    focus_target: Literal["lit", "num"]


class SimulationFeatureOption(BaseModel):
    feature: str
    kode: str
    label: str
    arti: str
    tema: str
    tema_label: str
    arah: str
    kind: Literal["numeric", "categorical"]
    current: float | str | None = None
    is_imputed: bool = False
    median: float | None = None
    p05: float | None = None
    p75: float | None = None
    p95: float | None = None
    min: float | None = None
    max: float | None = None
    data_min: float | None = None
    data_max: float | None = None
    max_note: str | None = None
    range_note: str | None = None
    step: float | None = None
    options: list[str] = []
    shap_lit: float = 0.0
    shap_num: float = 0.0


class SimulationPreset(BaseModel):
    id: str
    label: str
    description: str
    overrides: dict[str, float | str]


class SimulationOptionsOut(BaseModel):
    supported: bool
    unsupported_reason: str | None = None
    model_key: str
    model_name: str
    baseline: SimulationSnapshot
    features: list[SimulationFeatureOption] = []
    presets: list[SimulationPreset] = []
    catatan: str = ""


class SimulationRequest(BaseModel):
    overrides: dict[str, float | int | str] = {}


class SimulationDiff(BaseModel):
    lit: float
    num: float
    lit_category_changed: bool
    num_category_changed: bool


class SimulationAppliedChange(BaseModel):
    feature: str
    label: str
    before: float | str | None = None
    after: float | str


class SimulationResultOut(BaseModel):
    baseline: SimulationSnapshot
    simulated: SimulationSnapshot
    diff: SimulationDiff
    applied_changes: list[SimulationAppliedChange] = []
    catatan: str = ""
