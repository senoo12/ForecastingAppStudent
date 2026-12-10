"""Mengubah objek ORM (ForecastRun/ForecastResult/School) jadi dict yang cocok
dengan schema Pydantic di app/schemas/forecast_run.py, supaya logikanya tidak
diduplikasi di tiap endpoint."""
from app.models.forecast import ForecastResult, ForecastRun
from app.models.forecast_model import ForecastModelMeta
from app.models.school import School


def school_ref(school: School | None) -> dict | None:
    if school is None:
        return None
    return {
        "id": school.id, "npsn": school.npsn, "name": school.name,
        "province": school.province.name if school.province else None,
    }


def forecast_result_out(result: ForecastResult, school: School | None = None) -> dict:
    return {
        "id": result.id, "run_id": result.run_id, "school": school_ref(school),
        "label": result.label, "last_year": result.last_year, "target_year": result.target_year,
        "lit": {"last": result.lit_last, "predicted": result.lit_predicted,
                "delta": result.lit_predicted - result.lit_last, "category": result.lit_category},
        "num": {"last": result.num_last, "predicted": result.num_predicted,
                "delta": result.num_predicted - result.num_last, "category": result.num_category},
        "overall_category": result.overall_category, "trend": result.trend,
        "focus_target": result.focus_target, "history": result.history,
    }


def is_stale(run: ForecastRun, current_versions: dict[str, int]) -> bool:
    for school_id, version_at_run in (run.data_versions or {}).items():
        if current_versions.get(school_id, version_at_run) != version_at_run:
            return True
    return False


def forecast_run_out(run: ForecastRun, model_meta: ForecastModelMeta, *, school_count: int | None,
                      stale: bool) -> dict:
    return {
        "id": run.id, "scope": run.scope, "model": {"id": model_meta.id, "name": model_meta.name},
        "target_year": run.target_year, "school_count": school_count, "stale": stale,
        "created_at": run.created_at,
    }


def forecast_run_detail_out(run: ForecastRun, model_meta: ForecastModelMeta, results: list[dict], *,
                             school_count: int | None, stale: bool) -> dict:
    base = forecast_run_out(run, model_meta, school_count=school_count, stale=stale)
    base.update(warnings=run.warnings, source_rows=run.source_rows, results=results)
    return base
