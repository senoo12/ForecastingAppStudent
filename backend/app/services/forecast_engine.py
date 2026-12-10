"""Menjalankan forecast (sekolah sendiri, banyak sekolah, atau satu Indonesia) dan
menyiapkan objek ORM (ForecastRun/ForecastResult) untuk disimpan oleh endpoint pemanggil."""
import uuid

from app.core.errors import ApiError
from app.models.forecast import ForecastResult, ForecastRun
from app.models.forecast_model import ForecastModelMeta
from app.models.school import School
from app.models.student import StudentRecord
from app.services.aggregate import (build_feature_row, national_year_profile, school_year_profile,
                                     yearly_series)
from app.services.registry import registry
from app.services.scoring import category_for, focus_target_for, trend_for


def _model_or_422(model_meta: ForecastModelMeta):
    if model_meta.key not in registry.models:
        raise ApiError(422, "model_unavailable", f"Model '{model_meta.name}' belum tersedia di server.")
    return registry.models[model_meta.key]


def _result_for_profile(
    *, profile: dict, history: list[dict], last_year: int, model_key: str, label: str,
    school_id: uuid.UUID | None,
) -> ForecastResult:
    m = registry.models[model_key]
    num_cols, cat_cols = list(m.ckpt["num_cols"]), list(m.ckpt["cat_cols"])
    row = build_feature_row(num_cols, cat_cols, profile)

    try:
        forecast_resp = registry.forecast(model_key, row)
    except ValueError as e:
        raise ApiError(422, "model_feature_error", str(e))
    if "num" not in forecast_resp.forecast or "lit" not in forecast_resp.forecast:
        raise ApiError(422, "model_unavailable", "Model ini tidak memprediksi kedua target (lit dan num).")
    predicted_lit = forecast_resp.forecast["lit"]
    predicted_num = forecast_resp.forecast["num"]
    last_lit, last_num = profile["lit"], profile["num"]

    shap = registry.explain(model_key, row, top=8)

    trend = trend_for(last_lit, last_num, predicted_lit, predicted_num)
    overall_category = category_for((predicted_lit + predicted_num) / 2)

    return ForecastResult(
        id=uuid.uuid4(),
        school_id=school_id,
        label=label,
        last_year=last_year,
        target_year=last_year + 1,
        lit_last=last_lit, lit_predicted=predicted_lit, lit_category=category_for(predicted_lit),
        num_last=last_num, num_predicted=predicted_num, num_category=category_for(predicted_num),
        overall_category=overall_category,
        trend=trend,
        focus_target=focus_target_for(predicted_lit, predicted_num),
        history=history,
        shap=shap,
        feature_row=row,
    )


def build_result_for_school(records: list[StudentRecord], model_meta: ForecastModelMeta,
                             school: School) -> tuple[ForecastResult, list[str]]:
    if not records:
        raise ApiError(422, "no_data", "Belum ada data. Unggah data terlebih dahulu.")
    _model_or_422(model_meta)

    history = yearly_series(records)
    years = {r.tahun for r in records}
    warnings = ["short_history"] if len(years) < 3 else []

    last_year = max(years)
    profile = school_year_profile([r for r in records if r.tahun == last_year])
    result = _result_for_profile(
        profile=profile, history=history, last_year=last_year, model_key=model_meta.key,
        label=school.name, school_id=school.id,
    )
    return result, warnings


def build_result_for_national(school_records: dict[uuid.UUID, list[StudentRecord]],
                               model_meta: ForecastModelMeta) -> tuple[ForecastResult, list[str], int]:
    """`school_records`: {school_id: [StudentRecord, ...]} untuk semua sekolah di database."""
    _model_or_422(model_meta)
    if not school_records:
        raise ApiError(422, "no_data", "Belum ada data sekolah sama sekali.")

    global_last_year = max(r.tahun for rows in school_records.values() for r in rows)

    # deret tahunan nasional: rata-rata antarsekolah (tanpa bobot jumlah siswa) per tahun.
    per_year_school_profiles: dict[int, list[dict]] = {}
    for rows in school_records.values():
        by_year: dict[int, list[StudentRecord]] = {}
        for r in rows:
            by_year.setdefault(r.tahun, []).append(r)
        for year, recs in by_year.items():
            per_year_school_profiles.setdefault(year, []).append(school_year_profile(recs))

    history = []
    for year, school_profiles in per_year_school_profiles.items():
        nat = national_year_profile(school_profiles)
        history.append({"year": year, "lit": round(nat["lit"], 4), "num": round(nat["num"], 4),
                         "n": len(school_profiles)})
    history.sort(key=lambda h: h["year"])
    warnings = ["short_history"] if len(per_year_school_profiles) < 3 else []

    national_profile = national_year_profile(per_year_school_profiles[global_last_year])
    source_rows = sum(len(recs) for recs in school_records.values()
                       if any(r.tahun == global_last_year for r in recs))
    result = _result_for_profile(
        profile=national_profile, history=history, last_year=global_last_year,
        model_key=model_meta.key,
        label=f"Satu Indonesia (rata-rata {len(school_records)} sekolah)",
        school_id=None,
    )
    return result, warnings, source_rows


def make_run(scope: str, model_meta: ForecastModelMeta, owner_school_id: uuid.UUID | None,
             created_by: uuid.UUID | None, target_year: int, source_rows: int | None,
             warnings: list[str], data_versions: dict[str, int]) -> ForecastRun:
    return ForecastRun(
        id=uuid.uuid4(), scope=scope, model_id=model_meta.id, owner_school_id=owner_school_id,
        created_by=created_by, target_year=target_year, source_rows=source_rows,
        warnings=warnings, data_versions=data_versions,
    )
