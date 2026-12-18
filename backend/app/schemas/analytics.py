from typing import Literal

from pydantic import BaseModel

from app.schemas.common import ProvinceOut
from app.schemas.forecast_run import RecommendationEvidence


class Overview(BaseModel):
    year: int | None = None
    total_schools: int
    stable_or_up_percent: float
    declining_percent: float
    special_attention_percent: float


class DistributionBucket(BaseModel):
    category: str
    count: int
    percent: int


class Distribution(BaseModel):
    target: str
    year: int | None = None
    buckets: list[DistributionBucket]


class ProvinceScoreBucket(BaseModel):
    category: str
    percent: int


class ProvinceScore(BaseModel):
    province: ProvinceOut
    target: str | None = None
    year: int | None = None
    score: float
    category: str
    school_count: int
    distribution: list[ProvinceScoreBucket] = []


class NationalRecommendationSummary(BaseModel):
    school_count: int
    attention_count: int
    attention_percent: float
    declining_count: int
    declining_percent: float
    upgraded_count: int
    avg_lit: float | None = None
    avg_num: float | None = None
    focus_target: Literal["lit", "num"]


class NationalPriorityIndicator(BaseModel):
    kode: str
    label: str
    affected_schools: int
    affected_percent: float
    avg_drag: float
    dapat_diubah_sekolah: bool = True


class NationalPriorityItem(BaseModel):
    tema: str
    title: str
    ringkas: str
    priority: Literal["tinggi", "sedang", "rendah"]
    affected_schools: int
    affected_percent: float
    avg_drag_lit: float = 0.0
    avg_drag_num: float = 0.0
    share_percent: float = 0.0
    description: str
    indikator: list[NationalPriorityIndicator] = []
    bukti: list[RecommendationEvidence] = []
    catatan: str = ""


class NationalFactorItem(BaseModel):
    kode: str
    label: str
    tema: str
    tema_label: str
    dapat_diubah_sekolah: bool
    share_percent: float
    avg_abs_impact: float
    neg_schools: int
    pos_schools: int
    arah_dominan: Literal["menahan", "menopang", "campuran"]


class BestPracticeSchool(BaseModel):
    school_id: str
    npsn: str | None = None
    school_name: str
    province_name: str | None = None
    jenjang: str | None = None
    region: str | None = None
    last_year: int
    target_year: int
    lit_last: float
    lit_predicted: float
    lit_delta: float
    lit_last_category: str
    lit_predicted_category: str
    num_last: float
    num_predicted: float
    num_delta: float
    num_last_category: str
    num_predicted_category: str
    upgraded: bool
    upgrade_label: str
    strengths: list[str] = []


class NationalRecommendationOut(BaseModel):
    target: Literal["all", "lit", "num"]
    year: int | None = None
    scope_label: str
    summary: NationalRecommendationSummary
    priorities: list[NationalPriorityItem] = []
    factors: list[NationalFactorItem] = []
    best_practices: list[BestPracticeSchool] = []
    catatan_umum: str = ""
