"""Unit tests untuk layanan Simulasi Skenario (What-If Simulator).

Dapat dijalankan dengan `pytest tests/test_simulation.py` atau `python3 -m unittest tests/test_simulation.py`
tanpa membutuhkan file checkpoint .pt asli (memakai stub ringan untuk ModelRegistry).
"""
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Stub modul berat (torch/numpy/pandas/sqlalchemy) bila dijalankan di lingkungan tanpa venv penuh
if "app.services.registry" not in sys.modules:
    try:
        from app.services import simulation  # noqa: F401
    except ModuleNotFoundError:
        class _FakeApiError(Exception):
            def __init__(self, status, code, message, details=None):
                super().__init__(message)
                self.status = status
                self.code = code
                self.message = message
                self.details = details

        sys.modules.setdefault("app.core.errors", types.ModuleType("app.core.errors"))
        sys.modules["app.core.errors"].ApiError = _FakeApiError
        sys.modules.setdefault("app.models.forecast", types.ModuleType("app.models.forecast"))
        sys.modules["app.models.forecast"].ForecastResult = object
        sys.modules.setdefault("app.models.forecast_model", types.ModuleType("app.models.forecast_model"))
        sys.modules["app.models.forecast_model"].ForecastModelMeta = object
        reg_mod = types.ModuleType("app.services.registry")
        reg_mod.registry = SimpleNamespace(models={}, forecast=None, explain=None)
        sys.modules["app.services.registry"] = reg_mod

from app.core.errors import ApiError
from app.services import simulation


class _FakeQuantiles:
    """Array 2D sederhana (n_quantiles x n_cols) tanpa bergantung pada numpy."""
    def __init__(self, cols: list[list[float]]):
        self._cols = cols
        self.shape = (len(cols[0]), len(cols))

    def __getitem__(self, key):
        r, c = key
        return self._cols[c][r]


def _make_model(num_cols, cat_cols, quantiles_cols, med, vocab):
    prep = SimpleNamespace(
        qt=SimpleNamespace(quantiles_=_FakeQuantiles(quantiles_cols)),
        med=med,
        vocab=vocab,
    )
    return SimpleNamespace(
        ckpt={"num_cols": num_cols, "cat_cols": cat_cols},
        prep=prep,
    )


def _make_result(feature_row, lit_last=60.0, lit_pred=62.0, num_last=55.0, num_pred=57.0):
    return SimpleNamespace(
        lit_last=lit_last,
        lit_predicted=lit_pred,
        num_last=num_last,
        num_predicted=num_pred,
        feature_row=feature_row,
        shap={},
    )


class TestSimulationService(unittest.TestCase):
    def setUp(self):
        self._orig_models = simulation.registry.models
        self._orig_forecast = simulation.registry.forecast
        self._orig_explain = simulation.registry.explain

        # Model E_sel tiruan: ada fitur kontekstual (tidak boleh diubah) & fitur operasional (boleh diubah)
        num_cols = ["lit_lag1", "num_lag1", "saf__lag1", "pnum__lag1", "ses_siswa__lag1"]
        cat_cols = ["sts_sek__lag1", "ketersediaan_internet__lag1"]
        q_cols = [
            [20.0, 40.0, 60.0, 75.0, 90.0, 98.0],   # lit_lag1
            [20.0, 40.0, 55.0, 70.0, 88.0, 95.0],   # num_lag1
            [30.0, 45.0, 65.0, 78.0, 90.0, 96.0],   # saf__lag1
            [25.0, 42.0, 62.0, 76.0, 89.0, 95.0],   # pnum__lag1
            [-2.0, -1.0, 0.0, 0.5, 1.2, 2.0],       # ses_siswa__lag1 (ubah=False)
        ]
        med = {"lit_lag1": 60.0, "num_lag1": 55.0, "saf__lag1": 65.0, "pnum__lag1": 62.0, "ses_siswa__lag1": 0.0}
        vocab = {"sts_sek__lag1": {"negeri": 1, "swasta": 2}, "ketersediaan_internet__lag1": {"ada": 1, "tidak ada": 2}}

        # Model A tiruan: tidak ada fitur yang bisa diubah sekolah
        model_a = _make_model(
            ["lit_lag1", "num_lag1"],
            ["sts_sek__lag1"],
            [[20.0, 60.0, 95.0], [20.0, 55.0, 95.0]],
            {"lit_lag1": 60.0, "num_lag1": 55.0},
            {"sts_sek__lag1": {"negeri": 1, "swasta": 2}},
        )

        simulation.registry.models = {
            "E_sel": _make_model(num_cols, cat_cols, q_cols, med, vocab),
            "A_identitas_wilayah": model_a,
        }

        def fake_forecast(mid, row):
            # Model linier sederhana: menaikkan saf/pnum/internet menaikkan skor prediksi
            saf = float(row.get("saf__lag1", 65.0))
            pnum = float(row.get("pnum__lag1", 62.0))
            inet_bonus = 1.5 if row.get("ketersediaan_internet__lag1") == "ada" else 0.0
            lit = 62.0 + 0.1 * (saf - 55.0) + 0.05 * (pnum - 50.0) + inet_bonus
            num = 57.0 + 0.05 * (saf - 55.0) + 0.15 * (pnum - 50.0) + inet_bonus
            return SimpleNamespace(forecast={"lit": lit, "num": num})

        def fake_explain(mid, row, top=8):
            return {
                "lit": {"items": [{"feature": "saf__lag1", "value": -1.2}, {"feature": "pnum__lag1", "value": -0.4}]},
                "num": {"items": [{"feature": "pnum__lag1", "value": -1.8}, {"feature": "saf__lag1", "value": -0.3}]},
            }

        simulation.registry.forecast = fake_forecast
        simulation.registry.explain = fake_explain

        self.meta_e = SimpleNamespace(key="E_sel", name="Model E-sel")
        self.meta_a = SimpleNamespace(key="A_identitas_wilayah", name="Model A")
        self.result = _make_result({
            "lit_lag1": 60.0,
            "num_lag1": 55.0,
            "saf__lag1": 55.0,
            "pnum__lag1": 50.0,
            "ses_siswa__lag1": -0.2,
            "sts_sek__lag1": "negeri",
            "ketersediaan_internet__lag1": "tidak ada",
        })

    def tearDown(self):
        simulation.registry.models = self._orig_models
        simulation.registry.forecast = self._orig_forecast
        simulation.registry.explain = self._orig_explain

    def test_options_filter_only_actionable_features(self):
        opts = simulation.build_simulation_options(self.result, self.meta_e)
        self.assertTrue(opts["supported"])
        names = [f["feature"] for f in opts["features"]]
        self.assertEqual(set(names), {"saf__lag1", "pnum__lag1", "ketersediaan_internet__lag1"})
        self.assertNotIn("lit_lag1", names)
        self.assertNotIn("ses_siswa__lag1", names)
        self.assertNotIn("sts_sek__lag1", names)
        # Preset rekomendasi & median harus terbentuk karena nilai awal di bawah median
        preset_ids = {p["id"] for p in opts["presets"]}
        self.assertIn("target_rekomendasi", preset_ids)
        self.assertIn("ke_median", preset_ids)

    def test_options_unsupported_for_model_a(self):
        opts = simulation.build_simulation_options(self.result, self.meta_a)
        self.assertFalse(opts["supported"])
        self.assertEqual(opts["features"], [])
        self.assertIn("Model B, D, atau E", opts["unsupported_reason"])

    def test_run_simulation_applies_numeric_and_categorical_overrides(self):
        out = simulation.run_simulation(
            self.result,
            self.meta_e,
            {"saf__lag1": 80.0, "pnum__lag1": 80.0, "ketersediaan_internet__lag1": "ada"},
        )
        self.assertEqual(len(out["applied_changes"]), 3)
        self.assertGreater(out["diff"]["lit"], 0)
        self.assertGreater(out["diff"]["num"], 0)
        self.assertAlmostEqual(out["simulated"]["lit"]["predicted"], 62.0 + 2.5 + 1.5 + 1.5, places=4)
        self.assertAlmostEqual(out["simulated"]["num"]["predicted"], 57.0 + 1.25 + 4.5 + 1.5, places=4)

    def test_run_simulation_rejects_non_actionable_feature(self):
        with self.assertRaises(ApiError) as ctx:
            simulation.run_simulation(self.result, self.meta_e, {"lit_lag1": 90.0})
        self.assertEqual(ctx.exception.code, "invalid_simulation_feature")

    def test_run_simulation_rejects_out_of_range_value(self):
        with self.assertRaises(ApiError) as ctx:
            simulation.run_simulation(self.result, self.meta_e, {"saf__lag1": 999.0})
        self.assertEqual(ctx.exception.code, "simulation_out_of_range")

    def test_run_simulation_empty_overrides_returns_baseline(self):
        out = simulation.run_simulation(self.result, self.meta_e, {})
        self.assertEqual(out["applied_changes"], [])
        self.assertEqual(out["diff"]["lit"], 0.0)
        self.assertEqual(out["diff"]["num"], 0.0)
        self.assertEqual(out["simulated"], out["baseline"])

    def test_options_include_max_value_explanation(self):
        # Pakai 21 titik kuantil agar indeks P95 (19) berbeda dari hard_max (20)
        q21 = [30.0 + i * 3.0 for i in range(20)] + [96.0]  # P95 = 87.0, hard_max = 96.0
        simulation.registry.models["E_sel_q21"] = _make_model(
            ["lit_lag1", "num_lag1", "saf__lag1"],
            ["ketersediaan_internet__lag1"],
            [q21, q21, q21],
            {"lit_lag1": 60.0, "num_lag1": 55.0, "saf__lag1": 65.0},
            {"ketersediaan_internet__lag1": {"ada": 1, "tidak ada": 2}},
        )
        meta_q21 = SimpleNamespace(key="E_sel_q21", name="Model E-sel Q21")

        opts = simulation.build_simulation_options(self.result, meta_q21)
        by_feat = {f["feature"]: f for f in opts["features"]}
        saf = by_feat["saf__lag1"]
        self.assertEqual(saf["p05"], 33.0)
        self.assertEqual(saf["p95"], 87.0)
        self.assertEqual(saf["min"], 33.0)
        self.assertEqual(saf["max"], 87.0)
        self.assertEqual(saf["data_min"], 30.0)
        self.assertEqual(saf["data_max"], 96.0)
        self.assertIn("sebagian besar sekolah di Indonesia", saf["range_note"])
        self.assertIsNone(by_feat["ketersediaan_internet__lag1"]["range_note"])

        # Bila nilai sekolah sudah di atas P95 nasional (87.0), batas atas diperlebar mengikuti nilai sekolah
        high_res = _make_result({**self.result.feature_row, "saf__lag1": 94.0})
        opts_high = simulation.build_simulation_options(high_res, meta_q21)
        saf_high = {f["feature"]: f for f in opts_high["features"]}["saf__lag1"]
        self.assertEqual(saf_high["max"], 94.0)
        self.assertIn("mengikuti nilai sekolah ini", saf_high["range_note"])

        # Bila nilai sekolah di bawah P05 nasional (33.0), batas bawah diperlebar mengikuti nilai sekolah
        low_res = _make_result({**self.result.feature_row, "saf__lag1": 31.0})
        opts_low = simulation.build_simulation_options(low_res, meta_q21)
        saf_low = {f["feature"]: f for f in opts_low["features"]}["saf__lag1"]
        self.assertEqual(saf_low["min"], 31.0)
        self.assertIn("di bawah kisaran umum", saf_low["range_note"])


if __name__ == "__main__":
    unittest.main()
