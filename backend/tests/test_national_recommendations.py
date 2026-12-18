"""Unit tests untuk agregasi Rekomendasi Kemendikbud (build_national_recommendations)."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.recommendations import build_national_recommendations


def _pair(
    sid,
    name,
    province,
    jenjang="sma",
    lit_last=60.0,
    lit_pred=62.0,
    num_last=55.0,
    num_pred=56.0,
    shap_lit=None,
    shap_num=None,
):
    res = SimpleNamespace(
        label=name,
        last_year=2025,
        target_year=2026,
        lit_last=lit_last,
        lit_predicted=lit_pred,
        lit_category=None,
        num_last=num_last,
        num_predicted=num_pred,
        num_category=None,
        shap={
            "lit": {"items": shap_lit or []},
            "num": {"items": shap_num or []},
        },
    )
    school = SimpleNamespace(
        id=sid,
        npsn=f"1000000{sid}",
        name=name,
        jenjang=jenjang,
        region=province,
    )
    return (res, school, province)


class TestNationalRecommendations(unittest.TestCase):
    def test_empty_pairs(self):
        out = build_national_recommendations([], target="all", province_name="DKI Jakarta")
        self.assertEqual(out["summary"]["school_count"], 0)
        self.assertEqual(out["scope_label"], "Provinsi DKI Jakarta")
        self.assertEqual(out["priorities"], [])
        self.assertEqual(out["factors"], [])
        self.assertEqual(out["best_practices"], [])

    def test_aggregates_priorities_factors_and_best_practices(self):
        pairs = [
            # Sekolah 1: turun, butuh perhatian, ditahan iklim keamanan & pembelajaran
            _pair(
                1, "SMA Harapan 1", "Jawa Barat",
                lit_last=52.0, lit_pred=49.0, num_last=48.0, num_pred=45.0,
                shap_lit=[
                    {"feature": "lit_lag1", "value": -4.0},
                    {"feature": "saf__lag1", "value": -2.5},
                    {"feature": "plit__lag1", "value": -1.2},
                ],
                shap_num=[
                    {"feature": "num_lag1", "value": -3.5},
                    {"feature": "saf__lag1", "value": -1.5},
                    {"feature": "pnum__lag1", "value": -1.8},
                ],
            ),
            # Sekolah 2: naik kategori literasi (Sedang 66 -> Baik 73), ditopang pembelajaran & keamanan
            _pair(
                2, "SMA Maju 2", "Jawa Barat",
                lit_last=66.0, lit_pred=73.0, num_last=64.0, num_pred=67.0,
                shap_lit=[
                    {"feature": "lit_lag1", "value": 2.0},
                    {"feature": "plit__lag1", "value": 2.4},
                    {"feature": "saf__lag1", "value": 1.3},
                ],
                shap_num=[
                    {"feature": "num_lag1", "value": 1.5},
                    {"feature": "pnum__lag1", "value": 1.6},
                ],
            ),
            # Sekolah 3: ditahan inklusi (toc) dan keamanan (saf)
            _pair(
                3, "SMK Karya 3", "Jawa Barat", jenjang="smk",
                lit_last=58.0, lit_pred=56.0, num_last=54.0, num_pred=52.0,
                shap_lit=[
                    {"feature": "saf__lag1", "value": -1.6},
                    {"feature": "toc__lag1", "value": -1.1},
                ],
                shap_num=[
                    {"feature": "saf__lag1", "value": -1.0},
                ],
            ),
        ]

        out = build_national_recommendations(pairs, target="all", province_name="Jawa Barat")
        s = out["summary"]
        self.assertEqual(s["school_count"], 3)
        self.assertEqual(s["attention_count"], 2)  # sekolah 1 (49/45) & sekolah 3 (num 52 -> kurang)
        self.assertEqual(s["declining_count"], 2)
        self.assertEqual(s["upgraded_count"], 1)   # sekolah 2 naik Sedang -> Baik

        # Prioritas utama harus iklim_aman (menahan di sekolah 1 dan 3 dengan total drag terbesar)
        self.assertGreaterEqual(len(out["priorities"]), 3)
        self.assertEqual(out["priorities"][0]["tema"], "iklim_aman")
        self.assertEqual(out["priorities"][0]["affected_schools"], 2)
        self.assertTrue(len(out["priorities"][0]["bukti"]) > 0)

        # Tema inklusi tetap muncul tapi dengan disclaimer tanpa studi langsung
        inklusi = next(p for p in out["priorities"] if p["tema"] == "inklusi")
        self.assertEqual(inklusi["bukti"], [])
        self.assertIn("Belum ada studi", inklusi["catatan"])

        # Faktor dominan memiliki share > 0 dan terurut menurun
        self.assertGreater(len(out["factors"]), 0)
        shares = [f["share_percent"] for f in out["factors"]]
        self.assertEqual(shares, sorted(shares, reverse=True))

        # Praktik baik harus menampilkan SMA Maju 2 dengan status upgraded=True & kekuatan nyata
        self.assertEqual(len(out["best_practices"]), 1)
        bp = out["best_practices"][0]
        self.assertEqual(bp["school_name"], "SMA Maju 2")
        self.assertTrue(bp["upgraded"])
        self.assertIn("Sedang → Baik", bp["upgrade_label"])
        self.assertTrue(any("literasi" in st.lower() for st in bp["strengths"]))

    def test_target_num_filters_metrics(self):
        pairs = [
            _pair(
                1, "SMA Uji", "Bali",
                lit_last=66.0, lit_pred=73.0,  # lit naik kategori
                num_last=60.0, num_pred=58.0,  # num turun
                shap_lit=[{"feature": "plit__lag1", "value": 2.0}],
                shap_num=[{"feature": "pnum__lag1", "value": -2.0}],
            )
        ]
        out = build_national_recommendations(pairs, target="num")
        self.assertEqual(out["summary"]["upgraded_count"], 0)
        self.assertEqual(out["summary"]["declining_count"], 1)
        self.assertEqual(out["best_practices"], [])
        self.assertEqual(out["priorities"][0]["tema"], "pembelajaran")


if __name__ == "__main__":
    unittest.main()
