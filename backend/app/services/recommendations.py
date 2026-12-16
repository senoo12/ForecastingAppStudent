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
