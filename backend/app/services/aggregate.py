"""Agregasi data siswa -> deret tahunan dan baris fitur untuk model forecast
(lihat app/services/registry.py dan app/models/domain_columns.py).

Model forecast (FTTransformer) dilatih pada data level sekolah-tahun, bukan per
siswa, jadi data siswa yang tersimpan (per baris = satu siswa) diringkas jadi satu
baris per sekolah per tahun: skor lit/num dirata-rata, kolom B/D numerik dirata-rata,
kolom A/C kategorikal diambil nilai terbanyak (mode)."""
from collections import Counter
from statistics import mean
import re

from app.models.domain_columns import DOMAIN_NUMERIC_COLUMNS
from app.models.student import StudentRecord


# ---------------------------------------------------------------------------------------------
# Fitur survei latar belakang siswa (bg*). Model dilatih pada kolom TURUNAN per sekolah-tahun,
# bukan jawaban mentah. Resep ini disalin dari notebook pelatihan (sel `aggregate_to_school_year`):
#   bg1        -> bg1_m   : porsi siswa perempuan (huruf pertama A atau P)
#   bg5, bg6   -> bg5_A..N: porsi siswa per pilihan pekerjaan (one-hot per huruf A-N, lalu rata-rata)
#   bg lainnya -> bgN_m   : rata-rata indeks huruf pertama jawaban (A=0, B=1, ...);
#                          untuk bg3 dan bg4 huruf H ("Tidak tahu", indeks 7) dibuang
# Bila lebih dari separuh jawaban bukan huruf, dipakai nilai angkanya (sama seperti notebook).
# bg13 dan bg14 tidak dipakai model.
# ---------------------------------------------------------------------------------------------
BG_USED = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25]
_OPSI_PEKERJAAN = "ABCDEFGHIJKLMN"


def _letter_values(raw: list) -> list:
    """Indeks huruf pertama tiap jawaban (A=0). Kembali ke angka bila >50% jawaban bukan huruf."""
    def huruf(v):
        if isinstance(v, str) and v.strip():
            ch = v.strip().upper()[0]
            if "A" <= ch <= "Z":
                return float(ord(ch) - 65)
        return None
    idx = [huruf(v) for v in raw]
    if raw and sum(i is None for i in idx) / len(raw) > 0.5:
        idx = []
        for v in raw:
            try:
                idx.append(float(v))
            except (TypeError, ValueError):
                idx.append(None)
    return idx


def _rata(values: list):
    vals = [v for v in values if v is not None]
    return mean(vals) if vals else None


def bg_features(records_for_year: list) -> dict:
    """Hitung kolom bg turunan (bg7_m, bg5_A, ...) untuk satu sekolah-tahun dari jawaban siswa mentah."""
    out: dict = {}
    for i in BG_USED:
        col = f"bg{i}"
        raw = [r.extra.get(col) for r in records_for_year]
        if all(v in (None, "") for v in raw):
            continue                                   # kolom tidak diunggah: biarkan kosong
        if i == 1:
            fem = [(1.0 if v.strip().upper()[0] in ("A", "P") else 0.0)
                   if isinstance(v, str) and v.strip() else None for v in raw]
            out["bg1_m"] = _rata(fem)
        elif i in (5, 6):
            idx = _letter_values(raw)
            for k, huruf in enumerate(_OPSI_PEKERJAAN):
                out[f"{col}_{huruf}"] = _rata([None if v is None else float(v == k) for v in idx])
        else:
            idx = _letter_values(raw)
            if i in (3, 4):
                idx = [None if v == 7 else v for v in idx]   # H = "Tidak tahu"
            out[f"{col}_m"] = _rata(idx)
    return out


def _is_number(v) -> bool:
    if isinstance(v, bool):
        return False
    return isinstance(v, (int, float))


def _mode(values: list):
    values = [v for v in values if v not in (None, "")]
    if not values:
        return None
    return Counter(values).most_common(1)[0][0]


def yearly_series(records: list[StudentRecord]) -> list[dict]:
    """[{year, lit, num, n}], urut tahun naik."""
    by_year: dict[int, list[StudentRecord]] = {}
    for r in records:
        by_year.setdefault(r.tahun, []).append(r)
    out = []
    for year in sorted(by_year):
        rows = by_year[year]
        out.append({
            "year": year,
            "lit": round(mean(r.lit for r in rows), 4),
            "num": round(mean(r.num for r in rows), 4),
            "n": len(rows),
        })
    return out


def school_year_profile(records_for_year: list[StudentRecord]) -> dict:
    """Satu baris ringkasan sekolah-tahun: {"lit":.., "num":.., <kolom domain>: ..}."""
    profile: dict = {
        "lit": mean(r.lit for r in records_for_year),
        "num": mean(r.num for r in records_for_year),
    }
    columns: set[str] = set()
    for r in records_for_year:
        columns.update(r.extra.keys())
    for col in columns:
        raw = [r.extra.get(col) for r in records_for_year]
        if col in DOMAIN_NUMERIC_COLUMNS:
            nums = [v for v in raw if _is_number(v)]
            profile[col] = mean(nums) if nums else None
        else:
            profile[col] = _mode(raw)
    profile.update(bg_features(records_for_year))
    return profile


def national_year_profile(school_profiles: list[dict]) -> dict:
    """Rata-rata antarsekolah tanpa bobot jumlah siswa (lihat deskripsi /forecasts di spec)."""
    if not school_profiles:
        return {}
    keys: set[str] = set()
    for p in school_profiles:
        keys.update(p.keys())
    out: dict = {}
    for key in keys:
        values = [p.get(key) for p in school_profiles]
        nums = [v for v in values if _is_number(v)]
        if key in ("lit", "num") or (nums and len(nums) == len([v for v in values if v is not None])):
            out[key] = mean(nums) if nums else None
        else:
            out[key] = _mode(values)
    return out


def build_feature_row(num_cols: list[str], cat_cols: list[str], profile: dict) -> dict:
    """Terjemahkan satu profil sekolah-tahun (lit/num/kolom domain) ke nama kolom
    yang dipakai checkpoint model (beberapa dengan sufiks `__lag1`)."""
    row: dict = {}

    def _resolve(col: str):
        if col in ("num_lag1", "lit_lag1"):
            return profile.get(col[: -len("_lag1")])
        base = col[: -len("__lag1")] if col.endswith("__lag1") else col
        return profile.get(base)

    for c in num_cols:
        row[c] = _resolve(c)
    for c in cat_cols:
        v = _resolve(c)
        row[c] = str(v) if v is not None else None
    return row
