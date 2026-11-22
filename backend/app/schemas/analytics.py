from pydantic import BaseModel

from app.schemas.common import ProvinceOut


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
