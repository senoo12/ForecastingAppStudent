"""Simulasi skenario intervensi ("What-If Simulator") di atas hasil forecast.

Menggunakan `result.feature_row` sebagai kondisi dasar, lalu mengizinkan pengguna
mengubah indikator yang dapat diubah sekolah (`ubah=True` & `angka_bermakna=True`
di `katalog.py`) dalam rentang data latih yang realistis, kemudian menjalankan ulang
inferensi FT-Transformer tanpa mengubah data di database (stateless).
"""
import math

from app.core.errors import ApiError
from app.models.forecast import ForecastResult
from app.models.forecast_model import ForecastModelMeta
from app.services import katalog
from app.services.registry import registry
from app.services.scoring import category_for, focus_target_for, trend_for

CATATAN_SIMULASI = (
    "Simulasi ini bersifat eksploratif berdasarkan pola korelasi historis pada model FT-Transformer, "
    "bukan jaminan hubungan sebab-akibat. Galat uji model (RMSE) berkisar 5,9–8,3 poin, sehingga "
    "perubahan kecil sebaiknya dibaca sebagai petunjuk arah skenario."
)

_INTEGER_KEYS = {"jumlah_komp_milik", "jumlah_perpus"}


def _model_or_422(model_meta: ForecastModelMeta):
    m = registry.models.get(model_meta.key)
    if m is None:
        raise ApiError(422, "model_unavailable", f"Model '{model_meta.name}' belum tersedia di server.")
    return m


def _base_feature_row(result: ForecastResult, num_cols: list[str], cat_cols: list[str]) -> dict:
    """Salin baris fitur dasar dari ForecastResult dan pastikan kolom skor lag terisi."""
    raw = dict(result.feature_row or {})
    allowed = set(num_cols) | set(cat_cols)
    row = {k: v for k, v in raw.items() if k in allowed}
    if "lit_lag1" in num_cols and row.get("lit_lag1") in (None, ""):
        row["lit_lag1"] = float(result.lit_last)
    if "num_lag1" in num_cols and row.get("num_lag1") in (None, ""):
        row["num_lag1"] = float(result.num_last)
    return row


def _quantiles_for(prep, col_idx: int) -> tuple[float, float, float, float, float]:
    """Kembalikan (hard_min, p05, p75, p95, hard_max) dari QuantileTransformer."""
    q = prep.qt.quantiles_
    n_q = q.shape[0]
    hard_min = float(q[0, col_idx])
    hard_max = float(q[-1, col_idx])
    p05 = float(q[max(0, min(n_q - 1, int(round(0.05 * (n_q - 1))))), col_idx])
    p75 = float(q[max(0, min(n_q - 1, int(round(0.75 * (n_q - 1))))), col_idx])
    p95 = float(q[max(0, min(n_q - 1, int(round(0.95 * (n_q - 1))))), col_idx])
    return hard_min, p05, p75, p95, hard_max


def _range_note_for(
    lo: float,
    hi: float,
    p05: float,
    p95: float,
    hard_min: float,
    hard_max: float,
    current: float,
    median: float,
    fallback_hard: bool,
) -> str:
    """Penjelasan berbahasa awam mengenai batas angka (min–max) yang bisa dicoba di simulasi."""
    if fallback_hard:
        return (
            "Batas mengikuti angka terendah hingga tertinggi yang pernah tercatat pada sekolah "
            "di Indonesia untuk indikator ini."
        )

    low_expanded = lo < p05 - 1e-6
    high_expanded = hi > p95 + 1e-6

    if not low_expanded and not high_expanded:
        return (
            "Batas ini mengikuti kisaran yang umum dicapai sebagian besar sekolah di Indonesia "
            "(tidak selalu 0–100) agar simulasi tetap realistis."
        )

    if low_expanded and high_expanded:
        return (
            "Batas diperlebar agar tetap mencakup nilai sekolah ini dan nilai tengah sekolah "
            "di Indonesia dalam kisaran yang pernah tercatat."
        )

    if high_expanded:
        if current > hard_max + 1e-6 and abs(hi - hard_max) <= 1e-6:
            return "Batas atas berhenti di angka tertinggi yang pernah tercatat pada sekolah di Indonesia."
        if current > p95 + 1e-6:
            return (
                "Batas atas diperlebar mengikuti nilai sekolah ini yang sudah termasuk sangat tinggi "
                "dibanding sebagian besar sekolah di Indonesia."
            )
        return "Batas atas disesuaikan agar tetap mencakup nilai tengah sekolah di Indonesia."

    # low_expanded only
    if current < hard_min - 1e-6 and abs(lo - hard_min) <= 1e-6:
        return "Batas bawah berhenti di angka terendah yang pernah tercatat pada sekolah di Indonesia."
    if current < p05 - 1e-6:
        return (
            "Batas bawah diperlebar mengikuti nilai sekolah ini yang masih di bawah kisaran umum "
            "sekolah lain, sementara batas atas tetap pada kisaran realistis sekolah di Indonesia."
        )
    return "Batas bawah disesuaikan agar tetap mencakup nilai tengah sekolah di Indonesia."


def _step_for(col: str, lo: float, hi: float) -> float:
    span = hi - lo
    if katalog.kunci(col) in _INTEGER_KEYS:
        return 1.0
    if span <= 2.0:
        return 0.05
    if span <= 20.0:
        return 0.5
    if span <= 200.0:
        return 1.0
    return max(1.0, float(round(span / 100.0)))


def _round_value(col: str, val: float, step: float) -> float:
    if katalog.kunci(col) in _INTEGER_KEYS or step >= 1.0:
        return float(round(val))
    decimals = 2 if step < 0.1 else 1
    return float(round(val, decimals))


def _prediction_snapshot(last_lit: float, pred_lit: float, last_num: float, pred_num: float) -> dict:
    return {
        "lit": {
            "last": float(last_lit),
            "predicted": float(pred_lit),
            "delta": float(pred_lit - last_lit),
            "category": category_for(pred_lit),
        },
        "num": {
            "last": float(last_num),
            "predicted": float(pred_num),
            "delta": float(pred_num - last_num),
            "category": category_for(pred_num),
        },
        "overall_category": category_for((pred_lit + pred_num) / 2.0),
        "trend": trend_for(last_lit, last_num, pred_lit, pred_num),
        "focus_target": focus_target_for(pred_lit, pred_num),
    }


def _collect_actionable_specs(model_meta: ForecastModelMeta, result: ForecastResult, include_shap: bool = True):
    """Kumpulkan spesifikasi semua fitur yang dapat diubah sekolah untuk model pada run ini."""
    m = _model_or_422(model_meta)
    num_cols = list(m.ckpt["num_cols"])
    cat_cols = list(m.ckpt["cat_cols"])
    base_row = _base_feature_row(result, num_cols, cat_cols)

    shap_map: dict[str, dict[str, float]] = {}
    if include_shap:
        try:
            expl = registry.explain(model_meta.key, base_row, top=len(num_cols) + len(cat_cols))
        except Exception:
            expl = result.shap or {}
        for target in ("lit", "num"):
            for it in (expl.get(target) or {}).get("items", []):
                shap_map.setdefault(it["feature"], {})[target] = float(it["value"])

    specs: list[dict] = []

    for idx, col in enumerate(num_cols):
        e = katalog.info(col)
        if not e or not e["ubah"] or not katalog.angka_bermakna(col):
            continue
        hard_min, p05, p75, p95, hard_max = _quantiles_for(m.prep, idx)
        if not (math.isfinite(hard_min) and math.isfinite(hard_max)) or hard_max <= hard_min:
            continue

        median = float(m.prep.med[col])
        raw_val = base_row.get(col)
        is_imputed = False
        try:
            current = float(raw_val) if raw_val not in (None, "") else math.nan
        except (TypeError, ValueError):
            current = math.nan
        if not math.isfinite(current):
            current = median
            is_imputed = True

        # Rentang slider realistis (P05–P95), diperlebar bila nilai sekolah atau median di luar rentang itu
        lo, hi = p05, p95
        fallback_hard = hi <= lo
        if fallback_hard:
            lo, hi = hard_min, hard_max
        lo = max(hard_min, min(lo, current, median))
        hi = min(hard_max, max(hi, current, median))
        if hi <= lo:
            lo, hi = hard_min, hard_max
            fallback_hard = True

        step = _step_for(col, lo, hi)
        s_lit = round(shap_map.get(col, {}).get("lit", 0.0), 3)
        s_num = round(shap_map.get(col, {}).get("num", 0.0), 3)
        tema = e["tema"]
        range_note = _range_note_for(lo, hi, p05, p95, hard_min, hard_max, current, median, fallback_hard)

        specs.append({
            "feature": col,
            "kode": katalog.kunci(col).upper(),
            "label": katalog.label(col),
            "arti": e["arti"],
            "tema": tema,
            "tema_label": katalog.TEMA.get(tema, {}).get("ringkas", tema),
            "arah": e["arah"],
            "kind": "numeric",
            "current": round(current, 4),
            "is_imputed": is_imputed,
            "median": round(median, 4),
            "p05": round(p05, 4),
            "p75": round(min(hi, max(p75, median)), 4),
            "p95": round(p95, 4),
            "min": round(lo, 4),
            "max": round(hi, 4),
            "data_min": round(hard_min, 4),
            "data_max": round(hard_max, 4),
            "max_note": range_note,
            "range_note": range_note,
            "hard_min": hard_min,
            "hard_max": hard_max,
            "step": step,
            "options": [],
            "shap_lit": s_lit,
            "shap_num": s_num,
        })

    for col in cat_cols:
        e = katalog.info(col)
        if not e or not e["ubah"] or not katalog.angka_bermakna(col):
            continue
        options = list(m.prep.vocab[col].keys())
        if len(options) < 2:
            continue
        raw_val = base_row.get(col)
        current = None
        is_imputed = False
        if raw_val not in (None, ""):
            raw_s = str(raw_val)
            if raw_s in options:
                current = raw_s
            else:
                match = next((o for o in options if o.lower() == raw_s.lower()), None)
                current = match
        if current is None:
            current = options[0]
            is_imputed = True

        s_lit = round(shap_map.get(col, {}).get("lit", 0.0), 3)
        s_num = round(shap_map.get(col, {}).get("num", 0.0), 3)
        tema = e["tema"]

        specs.append({
            "feature": col,
            "kode": katalog.kunci(col).upper(),
            "label": katalog.label(col),
            "arti": e["arti"],
            "tema": tema,
            "tema_label": katalog.TEMA.get(tema, {}).get("ringkas", tema),
            "arah": e["arah"],
            "kind": "categorical",
            "current": current,
            "is_imputed": is_imputed,
            "median": None,
            "p05": None,
            "p75": None,
            "p95": None,
            "min": None,
            "max": None,
            "data_min": None,
            "data_max": None,
            "max_note": None,
            "range_note": None,
            "hard_min": None,
            "hard_max": None,
            "step": None,
            "options": options,
            "shap_lit": s_lit,
            "shap_num": s_num,
        })

    # Prioritaskan indikator yang saat ini menahan skor dan punya pengaruh SHAP terbesar
    specs.sort(
        key=lambda f: (
            0 if min(f["shap_lit"], f["shap_num"]) < -0.05 else 1,
            -(abs(f["shap_lit"]) + abs(f["shap_num"])),
            f["label"],
        )
    )
    return m, base_row, specs


def _build_presets(specs: list[dict]) -> list[dict]:
    presets: list[dict] = []

    # 1. Perbaiki indikator penahan utama (SHAP negatif & arah naik)
    rekom_overrides: dict[str, float] = {}
    for f in specs:
        if f["kind"] != "numeric" or f["arah"] != "naik":
            continue
        if min(f["shap_lit"], f["shap_num"]) >= -0.05:
            continue
        target = max(f["median"], f["p75"])
        if f["current"] < target - 1e-6:
            rekom_overrides[f["feature"]] = _round_value(f["feature"], min(f["max"], target), f["step"])
        if len(rekom_overrides) >= 6:
            break
    if rekom_overrides:
        presets.append({
            "id": "target_rekomendasi",
            "label": "Perbaiki indikator penahan utama",
            "description": (
                f"Menaikkan {len(rekom_overrides)} indikator dengan kontribusi negatif terbesar "
                "ke tingkat kuartil atas (P75)."
            ),
            "overrides": rekom_overrides,
        })

    # 2. Samakan indikator tertinggal ke nilai tengah (median)
    median_overrides: dict[str, float] = {}
    for f in specs:
        if f["kind"] != "numeric" or f["arah"] != "naik":
            continue
        if f["current"] < f["median"] - 1e-6:
            median_overrides[f["feature"]] = _round_value(f["feature"], f["median"], f["step"])
    if median_overrides:
        presets.append({
            "id": "ke_median",
            "label": "Samakan ke nilai tengah nasional",
            "description": (
                f"Menaikkan {len(median_overrides)} indikator yang masih di bawah nilai tengah "
                "agar sejajar dengan median sekolah lain."
            ),
            "overrides": median_overrides,
        })

    # 3. Target kuartil atas (P75) pada 6 indikator teratas
    p75_overrides: dict[str, float] = {}
    for f in specs:
        if f["kind"] != "numeric" or f["arah"] != "naik":
            continue
        if f["current"] < f["p75"] - 1e-6:
            p75_overrides[f["feature"]] = _round_value(f["feature"], min(f["max"], f["p75"]), f["step"])
        if len(p75_overrides) >= 6:
            break
    if p75_overrides and p75_overrides != rekom_overrides:
        presets.append({
            "id": "kuartil_atas",
            "label": "Target kuartil atas (6 indikator utama)",
            "description": (
                f"Menaikkan {len(p75_overrides)} indikator paling berpengaruh ke persentil ke-75 "
                "data sekolah nasional."
            ),
            "overrides": p75_overrides,
        })

    return presets


def build_simulation_options(result: ForecastResult, model_meta: ForecastModelMeta) -> dict:
    _, _, specs = _collect_actionable_specs(model_meta, result, include_shap=True)
    baseline = _prediction_snapshot(
        result.lit_last, result.lit_predicted, result.num_last, result.num_predicted
    )
    supported = len(specs) > 0
    unsupported_reason = None
    if not supported:
        unsupported_reason = (
            f"Model '{model_meta.name}' tidak memuat indikator operasional yang dapat diubah sekolah "
            "(hanya konteks tetap atau indeks survei latar belakang). Gunakan Model B, D, atau E untuk "
            "menjalankan simulasi skenario."
        )

    public_specs = [
        {k: v for k, v in s.items() if k not in ("hard_min", "hard_max")}
        for s in specs
    ]

    return {
        "supported": supported,
        "unsupported_reason": unsupported_reason,
        "model_key": model_meta.key,
        "model_name": model_meta.name,
        "baseline": baseline,
        "features": public_specs,
        "presets": _build_presets(specs) if supported else [],
        "catatan": CATATAN_SIMULASI,
    }


def run_simulation(
    result: ForecastResult, model_meta: ForecastModelMeta, overrides: dict[str, float | int | str]
) -> dict:
    _, base_row, specs = _collect_actionable_specs(model_meta, result, include_shap=False)
    if not specs:
        raise ApiError(
            422,
            "simulation_unsupported",
            f"Model '{model_meta.name}' tidak mendukung simulasi intervensi. Gunakan Model B, D, atau E.",
        )

    spec_by_name = {s["feature"]: s for s in specs}
    simulated_row = dict(base_row)
    applied_changes: list[dict] = []

    for feat, val in (overrides or {}).items():
        spec = spec_by_name.get(feat)
        if spec is None:
            raise ApiError(
                422,
                "invalid_simulation_feature",
                f"Indikator '{feat}' tidak dapat diubah pada simulasi untuk model ini.",
                {"field": feat},
            )
        if spec["kind"] == "numeric":
            if isinstance(val, bool):
                raise ApiError(422, "invalid_simulation_value", f"Nilai '{spec['label']}' harus berupa angka.",
                               {"field": feat})
            try:
                num_val = float(val)
            except (TypeError, ValueError):
                raise ApiError(422, "invalid_simulation_value", f"Nilai '{spec['label']}' harus berupa angka.",
                               {"field": feat})
            if not math.isfinite(num_val):
                raise ApiError(422, "invalid_simulation_value", f"Nilai '{spec['label']}' tidak valid.",
                               {"field": feat})
            lo = min(spec["hard_min"], spec["min"])
            hi = max(spec["hard_max"], spec["max"])
            if num_val < lo - 1e-6 or num_val > hi + 1e-6:
                raise ApiError(
                    422,
                    "simulation_out_of_range",
                    f"Nilai '{spec['label']}' harus berada di rentang {lo:.2f} sampai {hi:.2f}.",
                    {"field": feat},
                )
            num_val = min(hi, max(lo, num_val))
            simulated_row[feat] = num_val
            if abs(num_val - float(spec["current"])) > 1e-6:
                applied_changes.append({
                    "feature": feat,
                    "label": spec["label"],
                    "before": spec["current"],
                    "after": round(num_val, 4),
                })
        else:
            str_val = str(val).strip()
            match = next((o for o in spec["options"] if o == str_val or o.lower() == str_val.lower()), None)
            if match is None:
                raise ApiError(
                    422,
                    "invalid_simulation_value",
                    f"Pilihan '{str_val}' tidak valid untuk '{spec['label']}'.",
                    {"field": feat},
                )
            simulated_row[feat] = match
            if match != spec["current"]:
                applied_changes.append({
                    "feature": feat,
                    "label": spec["label"],
                    "before": spec["current"],
                    "after": match,
                })

    baseline = _prediction_snapshot(
        result.lit_last, result.lit_predicted, result.num_last, result.num_predicted
    )

    if not applied_changes:
        simulated = baseline
    else:
        try:
            sim_resp = registry.forecast(model_meta.key, simulated_row)
        except ValueError as e:
            raise ApiError(422, "model_feature_error", str(e))
        if "lit" not in sim_resp.forecast or "num" not in sim_resp.forecast:
            raise ApiError(422, "model_unavailable", "Model ini tidak memprediksi kedua target (lit dan num).")
        simulated = _prediction_snapshot(
            result.lit_last, sim_resp.forecast["lit"], result.num_last, sim_resp.forecast["num"]
        )

    diff = {
        "lit": round(simulated["lit"]["predicted"] - baseline["lit"]["predicted"], 4),
        "num": round(simulated["num"]["predicted"] - baseline["num"]["predicted"], 4),
        "lit_category_changed": simulated["lit"]["category"] != baseline["lit"]["category"],
        "num_category_changed": simulated["num"]["category"] != baseline["num"]["category"],
    }

    return {
        "baseline": baseline,
        "simulated": simulated,
        "diff": diff,
        "applied_changes": applied_changes,
        "catatan": CATATAN_SIMULASI,
    }
