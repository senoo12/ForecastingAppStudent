"""Menyusun rekomendasi dari hasil prediksi dan kontribusi tiap faktor (pendekatan SHAP).

Berbeda dari versi sebelumnya (templat tetap + tiga nama kolom mentah), mesin ini:
  1. memakai TANDA kontribusi: faktor yang menahan prediksi jadi area perbaikan, yang menaikkan jadi kekuatan;
  2. membuang faktor yang tidak bisa diubah sekolah (wilayah, status, skor tahun lalu) dari saran,
     lalu menampilkannya terpisah sebagai konteks;
  3. mengelompokkan faktor ke tema (rasa aman, pembelajaran, guru, sarana, dukungan sosial-ekonomi),
     sehingga prioritas ditentukan oleh besarnya poin skor yang tertahan, bukan oleh templat;
  4. menyertakan angka (nilai sekolah vs nilai tengah sekolah lain) dan bukti
     lengkap dengan jenjang studi dan kekuatannya, sesuai aturan di Rangkuman_Paper_Rekomendasi_EduCast.

Semua ambang ada di konstanta di bawah supaya mudah disetel dan dibahas dengan dosen.
"""
from app.services import katalog
from app.services.scoring import category_for

_CAT_RANK = {
    "perlu_perhatian": 0,
    "kurang": 1,
    "sedang": 2,
    "baik": 3,
    "sangat_baik": 4,
}
_CAT_LABEL = {
    "perlu_perhatian": "Perlu Perhatian",
    "kurang": "Kurang",
    "sedang": "Sedang",
    "baik": "Baik",
    "sangat_baik": "Sangat Baik",
}

_TARGET_LABEL = {"lit": "literasi", "num": "numerasi"}

# Ambang dalam poin skor (skala 0-100). Galat model (RMSE uji) sekitar 5-8 poin,
# jadi selisih kecil hanya boleh dibaca sebagai petunjuk arah, bukan angka pasti.
MIN_DRAG = 0.15        # di bawah ini dianggap derau, tidak dibuatkan rekomendasi
SEDANG_DRAG = 0.40     # >= ini: prioritas sedang
TINGGI_DRAG = 1.00     # >= ini DAN porsi >= TINGGI_SHARE: prioritas tinggi
TINGGI_SHARE = 0.30
MAKS_REKOMENDASI = 4
MIN_KEKUATAN = 0.30

_TEMA_AKSI = ("iklim_aman", "pembelajaran", "guru", "sarpras", "sosek", "inklusi")
_KEKUATAN_RANK = {"sedang": 3, "lemah-sedang": 2, "lemah": 1, "sangat lemah": 0}

CATATAN_UMUM = (
    "Faktor di atas adalah yang paling menentukan hasil prediksi menurut model, berdasarkan pola pada data historis "
    "sekolah-sekolah lain. Ini menunjukkan keterkaitan, bukan jaminan bahwa mengubah satu faktor pasti menaikkan skor. "
    "Selisih di bawah satu poin berada dalam kisaran galat model.")


def _faktor_utama(per_target: dict, n: int = 5) -> dict:
    """Faktor paling berpengaruh per target (termasuk konteks), ditulis sebagai kalimat awam."""
    out = {}
    for t, rec in per_target.items():
        pilih = sorted((r for r in rec if r["tema"] != "skor_lalu"), key=lambda r: abs(r["v"]), reverse=True)[:n]
        daftar = []
        for r in pilih:
            d = _detail(r)
            kalimat = (f"{r['label']}" + (f" ({d})" if d else "") +
                       f" {'menahan' if r['v'] < 0 else 'menopang'} prediksi {_TARGET_LABEL[t]} sekitar {_p(r['v'])} poin")
            kalimat += "." if r["ubah"] else ", dan ini konteks yang tidak dapat diubah sekolah."
            if not r["selaras"]:
                kalimat += " Pola ini tidak sejalan dengan nilai sekolah, jadi tafsirkan dengan hati-hati."
            daftar.append({"kode": r["kode"], "label": r["label"], "pengaruh": round(r["v"], 2) + 0.0,
                           "dapat_diubah_sekolah": bool(r["ubah"]), "kalimat": kalimat})
        out[t] = daftar
    return out


def _p(x: float) -> str:
    """Poin skor, pembulatan 1 desimal, koma sebagai pemisah desimal."""
    return f"{abs(x):.1f}".replace(".", ",")


def _nilai_banding(feature: str, row: dict, medians: dict | None):
    raw = (row or {}).get(feature)
    nilai = katalog.arti_nilai(feature, raw)
    tengah = medians.get(feature) if medians else None
    banding = katalog.arti_nilai(feature, tengah) if isinstance(raw, (int, float)) else None
    pos = katalog.posisi(raw, tengah) if isinstance(raw, (int, float)) else None
    return nilai, banding, pos


def _detail(r: dict) -> str:
    """Keterangan singkat posisi sekolah; angka hanya dipakai bila bermakna bagi awam."""
    if r["nilai"] is not None and r["banding"] is not None and r["posisi"]:
        return f"nilai sekolah {r['nilai']}, {r['posisi']} nilai tengah sekolah lain {r['banding']}"
    if r["posisi"]:
        return f"{r['posisi']} nilai tengah sekolah lain"
    if r["nilai"] is not None:
        return f"nilai sekolah: {r['nilai']}"
    return ""


def _ikut(r: dict, tema: str, menahan: bool) -> bool:
    """Apakah faktor ini dihitung sebagai area perbaikan (menahan) atau kekuatan (menopang) pada tema."""
    if r["tema"] != tema:
        return False
    if menahan:
        # latar sosial-ekonomi tidak diubah sekolah, tetapi dampaknya dapat dikompensasi
        kompensasi = tema == "sosek" and r["kode"] in ("SES_SISWA", "SES_SEKOLAH")
        return (r["ubah"] or kompensasi) and r["selaras"]
    return bool(r["ubah"]) and r["selaras"]


def _kumpulkan(explanation: dict, target: str, row: dict, medians: dict | None) -> list[dict]:
    rec = []
    for it in (explanation or {}).get(target, {}).get("items", []):
        e = katalog.info(it["feature"])
        if e is None:
            continue
        nilai, banding, pos = _nilai_banding(it["feature"], row, medians)
        v = float(it["value"])
        selaras = True
        if e["arah"] == "naik" and pos in ("di atas", "di bawah"):
            selaras = (v < 0) == (pos == "di bawah")      # nilai di bawah tengah + menahan = sejalan
        rec.append(dict(feature=it["feature"], kode=katalog.kunci(it["feature"]).upper(), v=float(it["value"]), selaras=selaras,
                        label=katalog.label(it["feature"]), tema=e["tema"], ubah=e["ubah"], arah=e["arah"],
                        nilai=nilai, banding=banding, posisi=pos))
    return rec


def _bukti(tema: str) -> list[dict]:
    out = []
    for nomor in katalog.TEMA[tema]["bukti"]:
        b = katalog.BUKTI[nomor]
        out.append({"nomor": nomor, **{k: b[k] for k in ("rujukan", "jenjang", "jenis", "kekuatan", "temuan")}})
    return out


def _ringkasan(result, explanation: dict, row: dict) -> dict:
    out = {}
    for t in ("lit", "num"):
        pred, last = getattr(result, f"{t}_predicted"), getattr(result, f"{t}_last")
        delta = pred - last
        arah = "naik" if delta >= 0 else "turun"
        lag = next((it for it in (explanation or {}).get(t, {}).get("items", [])
                    if katalog.kunci(it["feature"]) == t and it["feature"].endswith("_lag1")), None)
        kalimat = (f"Prediksi {_TARGET_LABEL[t]} {result.target_year} adalah {_p(pred)}, {arah} {_p(delta)} poin "
                   f"dari {result.last_year} ({_p(last)}).")
        if lag is not None:
            kalimat += (f" Capaian tahun lalu adalah faktor paling berpengaruh "
                        f"({'menahan' if lag['value'] < 0 else 'menopang'} sekitar {_p(lag['value'])} poin "
                        f"dibanding sekolah bernilai tengah), tetapi tidak bisa diubah sekarang.")
        out[t] = kalimat
    return out


def build_recommendations(result, explanation: dict | None = None, medians: dict | None = None) -> dict:
    """`result`: ForecastResult (lit/num predicted & last, focus_target, feature_row, shap, last_year, target_year).
    `explanation`: keluaran `registry.explain(..., top=40)`; bila kosong dipakai `result.shap` (hanya 8 teratas).
    `medians`: {nama_kolom: nilai tengah data latih} untuk pembanding angka; opsional."""
    explanation = explanation or (result.shap or {})
    row = result.feature_row or {}

    per_target = {t: _kumpulkan(explanation, t, row, medians) for t in ("lit", "num")}

    # ---- agregasi per tema: berapa poin yang tertahan / tertopang ----
    drag = {tema: {"lit": 0.0, "num": 0.0} for tema in _TEMA_AKSI}
    push = {tema: {"lit": 0.0, "num": 0.0} for tema in _TEMA_AKSI}
    for t, rec in per_target.items():
        for r in rec:
            for tema in _TEMA_AKSI:
                if _ikut(r, tema, menahan=r["v"] < 0):
                    (drag if r["v"] < 0 else push)[tema][t] += abs(r["v"])

    total_drag = sum(sum(v.values()) for v in drag.values()) or 1e-9
    kandidat = []
    for tema, d in drag.items():
        s = d["lit"] + d["num"]
        if s >= MIN_DRAG:
            kandidat.append((tema, s))
    kandidat.sort(key=lambda x: x[1], reverse=True)

    items = []
    for tema, s in kandidat[:MAKS_REKOMENDASI]:
        share = s / total_drag
        prioritas = "tinggi" if (s >= TINGGI_DRAG and share >= TINGGI_SHARE) else \
                    "sedang" if s >= SEDANG_DRAG else "rendah"

        # indikator pendorong: yang menahan prediksi di tema ini, digabung dua target
        gabung: dict[str, dict] = {}
        for t, rec in per_target.items():
            for r in rec:
                if r["v"] >= 0 or not _ikut(r, tema, menahan=True):
                    continue
                g = gabung.setdefault(r["feature"], dict(r, pengaruh={"lit": 0.0, "num": 0.0}))
                g["pengaruh"][t] = r["v"]
        terurut = sorted(gabung.values(), key=lambda g: abs(g["pengaruh"]["lit"]) + abs(g["pengaruh"]["num"]),
                         reverse=True)[:3]

        indikator = []
        for g in terurut:
            indikator.append({
                "kode": g["kode"], "label": g["label"], "nilai": g["nilai"], "pembanding": g["banding"], "posisi": g["posisi"],
                "pengaruh": {k: round(v, 2) + 0.0 for k, v in g["pengaruh"].items()},
                "arah_belum_pasti": g["arah"] == "?",
                "dapat_diubah_sekolah": bool(g["ubah"]),
            })

        # kalimat alasan berbasis angka
        bagian = []
        for g in terurut:
            d = _detail(g)
            bagian.append(f"{g['label']} ({d})" if d else g["label"])
        sisi = []
        if drag[tema]["lit"] >= MIN_DRAG:
            sisi.append(f"{_p(drag[tema]['lit'])} poin pada literasi")
        if drag[tema]["num"] >= MIN_DRAG:
            sisi.append(f"{_p(drag[tema]['num'])} poin pada numerasi")
        alasan = (f"Menurut model, {katalog.TEMA[tema]['ringkas']} menahan prediksi sekitar {' dan '.join(sisi)} "
                  f"dibanding sekolah dengan profil rata-rata.")
        if bagian:
            alasan += " Faktor yang paling berperan: " + "; ".join(bagian) + "."
        if tema == "sosek":
            alasan += " Faktor latar belakang ini tidak dapat diubah sekolah, tetapi dampaknya dapat dikompensasi."

        bukti = _bukti(tema)
        if bukti:
            terkuat = max(bukti, key=lambda b: _KEKUATAN_RANK.get(b["kekuatan"], 0))["kekuatan"]
            catatan = (f"Dasar bukti: {terkuat}. Hati-hati: studi pendukung berbeda jenjang atau jenis bukti, "
                       f"lihat rincian di bawah. Studi menunjukkan keterkaitan, bukan sebab-akibat.")
        else:
            catatan = ("Belum ada studi pada paper yang dikaji yang menguji hal ini langsung. "
                       "Anggap sebagai bahan diskusi, bukan saran berbasis bukti.")

        items.append({
            "priority": prioritas,
            "title": katalog.TEMA[tema]["judul"],
            "description": alasan,
            "tema": tema,
            "target": [t for t in ("lit", "num") if drag[tema][t] >= MIN_DRAG],
            "dampak": {"lit": round(-drag[tema]["lit"], 2) + 0.0, "num": round(-drag[tema]["num"], 2) + 0.0},
            "indikator": indikator,
            "bukti": bukti,
            "catatan": catatan,
        })

    # ---- kekuatan yang perlu dipertahankan ----
    kekuatan = []
    kuat = sorted(((tema, push[tema]["lit"] + push[tema]["num"]) for tema in _TEMA_AKSI),
                  key=lambda x: x[1], reverse=True)
    for tema, s in kuat[:2]:
        if s < MIN_KEKUATAN:
            continue
        sumber = sorted((r for rec in per_target.values() for r in rec if r["v"] > 0 and _ikut(r, tema, menahan=False)),
                        key=lambda r: r["v"], reverse=True)
        nama = []
        for r in sumber:
            if r["label"] not in nama:
                nama.append(r["label"])
        kekuatan.append({
            "title": f"Pertahankan: {katalog.TEMA[tema]['ringkas']}",
            "description": (f"Faktor ini menopang prediksi sekitar {_p(s)} poin (gabungan literasi dan numerasi). "
                            f"Yang paling menopang: {', '.join(nama[:3])}."),
            "tema": tema,
        })

    # ---- konteks: faktor berpengaruh yang tidak bisa diubah sekolah ----
    konteks = []
    lihat = {}
    for t, rec in per_target.items():
        for r in rec:
            if r["tema"] == "konteks":      # skor tahun lalu dibahas di ringkasan; latar sosek ada di rekomendasi
                lihat.setdefault(r["feature"], dict(r, v_t={}))["v_t"][t] = r["v"]
    for g in sorted(lihat.values(), key=lambda g: -sum(abs(x) for x in g["v_t"].values()))[:3]:
        total = sum(g["v_t"].values())
        if abs(total) < MIN_DRAG:
            continue
        konteks.append({
            "label": g["label"], "nilai": g["nilai"],
            "kalimat": (f"{g['label']}" + (f" ({g['nilai']})" if g["nilai"] else "") +
                        f" {'menahan' if total < 0 else 'menopang'} prediksi sekitar {_p(total)} poin. "
                        f"Ini konteks sekolah, bukan sesuatu yang diubah lewat program."),
        })

    if not items:
        items.append({
            "priority": "rendah",
            "title": "Tidak ada faktor yang menahan prediksi secara berarti",
            "description": ("Pada data yang tersedia, tidak ada kelompok faktor yang dapat diubah sekolah dan menahan "
                            "prediksi lebih dari kisaran derau model. Pantau indikator tiap tahun dan perbarui data."),
            "tema": None, "target": [], "dampak": {"lit": 0.0, "num": 0.0},
            "indikator": [], "bukti": [], "catatan": "",
        })

    return {
        "focus_target": result.focus_target,
        "ringkasan": _ringkasan(result, explanation, row),
        "faktor_utama": _faktor_utama(per_target),
        "items": items,
        "kekuatan": kekuatan,
        "konteks": konteks,
        "catatan_umum": CATATAN_UMUM,
    }


def _scope_label(province_name: str | None, jenjang: str | None) -> str:
    parts = []
    if jenjang:
        parts.append(f"Jenjang {jenjang.upper()}")
    if province_name:
        parts.append(f"Provinsi {province_name}")
    return " · ".join(parts) if parts else "Nasional"


def build_national_recommendations(
    pairs: list[tuple],
    target: str = "all",
    year: int | None = None,
    province_name: str | None = None,
    jenjang: str | None = None,
) -> dict:
    """Agregasi rekomendasi prioritas, faktor dominan (SHAP), dan praktik baik dari hasil
    forecast sekolah-sekolah di database untuk halaman Rekomendasi Kemendikbud.

    `pairs`: list of `(ForecastResult, School, province_name)`.
    `target`: 'all' (lit + num), 'lit', atau 'num'.
    """
    active_targets = ("lit", "num") if target == "all" else (target,)
    n_schools = len(pairs)
    resolved_year = year or (pairs[0][0].target_year if pairs else None)
    scope = _scope_label(province_name, jenjang)

    if n_schools == 0:
        return {
            "target": target,
            "year": resolved_year,
            "scope_label": scope,
            "summary": {
                "school_count": 0,
                "attention_count": 0,
                "attention_percent": 0.0,
                "declining_count": 0,
                "declining_percent": 0.0,
                "upgraded_count": 0,
                "avg_lit": None,
                "avg_num": None,
                "focus_target": "lit" if target != "num" else "num",
            },
            "priorities": [],
            "factors": [],
            "best_practices": [],
            "catatan_umum": CATATAN_UMUM,
        }

    attention_count = 0
    declining_count = 0
    upgraded_count = 0
    sum_lit = 0.0
    sum_num = 0.0

    # Agregasi per tema untuk Rekomendasi Prioritas
    theme_drag = {
        tema: {
            "lit": 0.0,
            "num": 0.0,
            "schools": set(),
            "indicators": {},  # kode -> {kode, label, total_drag, schools: set, dapat_diubah}
        }
        for tema in _TEMA_AKSI
    }

    # Agregasi per faktor untuk tab Faktor yang Memengaruhi
    factor_agg: dict[str, dict] = {}
    grand_abs = 0.0

    # Kandidat Praktik Baik
    practice_candidates: list[dict] = []

    for idx, (res, school, prov_name) in enumerate(pairs):
        sid = str(getattr(school, "id", idx))
        lit_last = float(res.lit_last)
        lit_pred = float(res.lit_predicted)
        num_last = float(res.num_last)
        num_pred = float(res.num_predicted)
        sum_lit += lit_pred
        sum_num += num_pred

        lit_last_cat = category_for(lit_last)
        num_last_cat = category_for(num_last)
        lit_pred_cat = res.lit_category or category_for(lit_pred)
        num_pred_cat = res.num_category or category_for(num_pred)

        # Hitung kategori perhatian, tren turun, dan naik kategori sesuai target aktif
        if target == "lit":
            needs_attn = lit_pred_cat in ("kurang", "perlu_perhatian")
            is_declining = lit_pred < lit_last
            lit_up = _CAT_RANK.get(lit_pred_cat, 0) > _CAT_RANK.get(lit_last_cat, 0)
            num_up = False
        elif target == "num":
            needs_attn = num_pred_cat in ("kurang", "perlu_perhatian")
            is_declining = num_pred < num_last
            lit_up = False
            num_up = _CAT_RANK.get(num_pred_cat, 0) > _CAT_RANK.get(num_last_cat, 0)
        else:
            needs_attn = (
                lit_pred_cat in ("kurang", "perlu_perhatian")
                or num_pred_cat in ("kurang", "perlu_perhatian")
            )
            is_declining = (lit_pred + num_pred) < (lit_last + num_last)
            lit_up = _CAT_RANK.get(lit_pred_cat, 0) > _CAT_RANK.get(lit_last_cat, 0)
            num_up = _CAT_RANK.get(num_pred_cat, 0) > _CAT_RANK.get(num_last_cat, 0)

        if needs_attn:
            attention_count += 1
        if is_declining:
            declining_count += 1
        is_upgraded = lit_up or num_up
        if is_upgraded:
            upgraded_count += 1

        # Baca SHAP tersimpan per target aktif
        shap_dict = res.shap or {}
        school_theme_drag = {tema: 0.0 for tema in _TEMA_AKSI}
        school_strengths: dict[str, dict] = {}

        for t in active_targets:
            items = (shap_dict.get(t) or {}).get("items", [])
            for it in items:
                feat = it.get("feature")
                if not feat:
                    continue
                e = katalog.info(feat)
                if e is None:
                    continue
                val = float(it.get("value", 0.0))
                abs_v = abs(val)
                kode = katalog.kunci(feat).upper()
                label = katalog.label(feat)
                tema = e["tema"]

                # 1. Agregasi faktor dominan global (termasuk skor_lalu & konteks)
                grand_abs += abs_v
                fa = factor_agg.setdefault(
                    kode,
                    {
                        "kode": kode,
                        "label": label,
                        "tema": tema,
                        "tema_label": katalog.TEMA.get(tema, {}).get("ringkas", tema),
                        "dapat_diubah_sekolah": bool(e["ubah"]),
                        "total_abs": 0.0,
                        "sum_signed": 0.0,
                        "neg_schools": set(),
                        "pos_schools": set(),
                    },
                )
                fa["total_abs"] += abs_v
                fa["sum_signed"] += val
                if val < -0.05:
                    fa["neg_schools"].add(sid)
                elif val > 0.05:
                    fa["pos_schools"].add(sid)

                # 2. Agregasi tema penahan skor untuk Rekomendasi Prioritas
                if tema in theme_drag and val < -0.05:
                    kompensasi = tema == "sosek" and kode in ("SES_SISWA", "SES_SEKOLAH")
                    if e["ubah"] or kompensasi:
                        theme_drag[tema][t] += abs_v
                        school_theme_drag[tema] += abs_v
                        ind = theme_drag[tema]["indicators"].setdefault(
                            kode,
                            {
                                "kode": kode,
                                "label": label,
                                "total_drag": 0.0,
                                "schools": set(),
                                "dapat_diubah_sekolah": bool(e["ubah"]),
                            },
                        )
                        ind["total_drag"] += abs_v
                        ind["schools"].add(sid)

                # 3. Kumpulkan kekuatan positif sekolah untuk Praktik Baik
                if e["ubah"] and val > 0.05:
                    st = school_strengths.setdefault(kode, {"label": label, "value": 0.0})
                    st["value"] += val

        for tema, d_sum in school_theme_drag.items():
            if d_sum >= MIN_DRAG:
                theme_drag[tema]["schools"].add(sid)

        # Catat kandidat Praktik Baik (naik kategori atau tren naik positif)
        lit_delta = lit_pred - lit_last
        num_delta = num_pred - num_last
        if target == "lit":
            score_delta = lit_delta
            score_pred = lit_pred
        elif target == "num":
            score_delta = num_delta
            score_pred = num_pred
        else:
            score_delta = (lit_delta + num_delta) / 2.0
            score_pred = (lit_pred + num_pred) / 2.0

        if is_upgraded or score_delta > 0.5:
            top_st = sorted(school_strengths.values(), key=lambda x: x["value"], reverse=True)[:3]
            if lit_up and num_up:
                up_label = f"Literasi & Numerasi naik kategori (+{_p(score_delta)} poin)"
            elif lit_up:
                up_label = f"Literasi: {_CAT_LABEL[lit_last_cat]} → {_CAT_LABEL[lit_pred_cat]}"
            elif num_up:
                up_label = f"Numerasi: {_CAT_LABEL[num_last_cat]} → {_CAT_LABEL[num_pred_cat]}"
            else:
                up_label = f"Diprediksi naik +{_p(score_delta)} poin"

            practice_candidates.append({
                "school_id": sid,
                "npsn": getattr(school, "npsn", None),
                "school_name": getattr(school, "name", res.label),
                "province_name": prov_name,
                "jenjang": getattr(school, "jenjang", None),
                "region": getattr(school, "region", None),
                "last_year": int(res.last_year),
                "target_year": int(res.target_year),
                "lit_last": round(lit_last, 2),
                "lit_predicted": round(lit_pred, 2),
                "lit_delta": round(lit_delta, 2),
                "lit_last_category": lit_last_cat,
                "lit_predicted_category": lit_pred_cat,
                "num_last": round(num_last, 2),
                "num_predicted": round(num_pred, 2),
                "num_delta": round(num_delta, 2),
                "num_last_category": num_last_cat,
                "num_predicted_category": num_pred_cat,
                "upgraded": is_upgraded,
                "upgrade_label": up_label,
                "strengths": [
                    f"{s['label']} (+{_p(s['value'])} poin)" for s in top_st
                ],
                "_sort_key": (1 if is_upgraded else 0, score_delta, score_pred),
            })

    # ---- Susun daftar Rekomendasi Prioritas ----
    total_all_theme_drag = sum(td["lit"] + td["num"] for td in theme_drag.values()) or 1e-9
    priorities = []
    for tema, td in theme_drag.items():
        affected_n = len(td["schools"])
        total_d = td["lit"] + td["num"]
        if affected_n == 0 or total_d < MIN_DRAG:
            continue
        share = total_d / total_all_theme_drag
        affected_pct = round(affected_n / n_schools * 100, 1)
        avg_lit = round(td["lit"] / affected_n, 2) if "lit" in active_targets else 0.0
        avg_num = round(td["num"] / affected_n, 2) if "num" in active_targets else 0.0

        prioritas = (
            "tinggi" if (share >= 0.25 or affected_pct >= 35.0)
            else "sedang" if (share >= 0.12 or affected_pct >= 15.0)
            else "rendah"
        )

        top_inds = sorted(
            td["indicators"].values(),
            key=lambda x: x["total_drag"],
            reverse=True,
        )[:4]
        indikator_out = [
            {
                "kode": x["kode"],
                "label": x["label"],
                "affected_schools": len(x["schools"]),
                "affected_percent": round(len(x["schools"]) / n_schools * 100, 1),
                "avg_drag": round(x["total_drag"] / max(len(x["schools"]), 1), 2),
                "dapat_diubah_sekolah": x["dapat_diubah_sekolah"],
            }
            for x in top_inds
        ]

        sisi = []
        if "lit" in active_targets and avg_lit >= MIN_DRAG:
            sisi.append(f"literasi sekitar {_p(avg_lit)} poin")
        if "num" in active_targets and avg_num >= MIN_DRAG:
            sisi.append(f"numerasi sekitar {_p(avg_num)} poin")

        desc = (
            f"Menahan prediksi pada {affected_n} dari {n_schools} sekolah ({_p(affected_pct)}%) "
            f"di cakupan {scope}"
        )
        if sisi:
            desc += f", dengan rata-rata dampak {' dan '.join(sisi)} pada sekolah terdampak"
        desc += "."
        if top_inds:
            desc += " Indikator pendorong utama: " + ", ".join(x["label"] for x in top_inds[:3]) + "."
        if tema == "sosek":
            desc += " Latar belakang ini tidak diubah langsung oleh sekolah, tetapi dapat dikompensasi lewat program dukungan belajar."

        bukti = _bukti(tema)
        if bukti:
            terkuat = max(bukti, key=lambda b: _KEKUATAN_RANK.get(b["kekuatan"], 0))["kekuatan"]
            catatan = (
                f"Dasar bukti: {terkuat}. Hati-hati: studi pendukung berbeda jenjang atau jenis bukti, "
                "lihat rincian di bawah. Studi menunjukkan keterkaitan, bukan sebab-akibat."
            )
        else:
            catatan = (
                "Belum ada studi pada paper yang dikaji yang menguji hal ini langsung. "
                "Anggap sebagai bahan diskusi, bukan saran berbasis bukti."
            )

        priorities.append({
            "tema": tema,
            "title": katalog.TEMA[tema]["judul"],
            "ringkas": katalog.TEMA[tema]["ringkas"],
            "priority": prioritas,
            "affected_schools": affected_n,
            "affected_percent": affected_pct,
            "avg_drag_lit": avg_lit,
            "avg_drag_num": avg_num,
            "share_percent": round(share * 100, 1),
            "description": desc,
            "indikator": indikator_out,
            "bukti": bukti,
            "catatan": catatan,
            "_sort_key": (total_d, affected_n),
        })

    priorities.sort(key=lambda x: x["_sort_key"], reverse=True)
    for p in priorities:
        p.pop("_sort_key", None)

    # ---- Susun daftar Faktor yang Memengaruhi ----
    denom = grand_abs or 1e-9
    sorted_factors = sorted(factor_agg.values(), key=lambda x: x["total_abs"], reverse=True)[:10]
    factors = []
    for fa in sorted_factors:
        neg_n = len(fa["neg_schools"])
        pos_n = len(fa["pos_schools"])
        if neg_n > pos_n * 1.3:
            arah = "menahan"
        elif pos_n > neg_n * 1.3:
            arah = "menopang"
        else:
            arah = "campuran"
        factors.append({
            "kode": fa["kode"],
            "label": fa["label"],
            "tema": fa["tema"],
            "tema_label": fa["tema_label"],
            "dapat_diubah_sekolah": fa["dapat_diubah_sekolah"],
            "share_percent": round(fa["total_abs"] / denom * 100, 1),
            "avg_abs_impact": round(fa["total_abs"] / (n_schools * len(active_targets)), 2),
            "neg_schools": neg_n,
            "pos_schools": pos_n,
            "arah_dominan": arah,
        })

    # ---- Susun daftar Praktik Baik ----
    practice_candidates.sort(key=lambda x: x["_sort_key"], reverse=True)
    best_practices = []
    for pc in practice_candidates[:8]:
        pc.pop("_sort_key", None)
        best_practices.append(pc)

    avg_lit_all = round(sum_lit / n_schools, 2)
    avg_num_all = round(sum_num / n_schools, 2)
    focus = (
        target if target in ("lit", "num")
        else ("lit" if avg_lit_all <= avg_num_all else "num")
    )

    return {
        "target": target,
        "year": resolved_year,
        "scope_label": scope,
        "summary": {
            "school_count": n_schools,
            "attention_count": attention_count,
            "attention_percent": round(attention_count / n_schools * 100, 1),
            "declining_count": declining_count,
            "declining_percent": round(declining_count / n_schools * 100, 1),
            "upgraded_count": upgraded_count,
            "avg_lit": avg_lit_all,
            "avg_num": avg_num_all,
            "focus_target": focus,
        },
        "priorities": priorities,
        "factors": factors,
        "best_practices": best_practices,
        "catatan_umum": CATATAN_UMUM,
    }
