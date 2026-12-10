from pydantic import BaseModel


class PageMeta(BaseModel):
    page: int
    per_page: int
    total: int
    total_pages: int


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict | None = None


class YearPoint(BaseModel):
    year: int
    lit: float
    num: float
    n: int | None = None


class ProvinceOut(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


def paginate(items: list, page: int, per_page: int, total: int) -> dict:
    total_pages = max(1, (total + per_page - 1) // per_page)
    return {
        "data": items,
        "meta": PageMeta(page=page, per_page=per_page, total=total, total_pages=total_pages),
    }
