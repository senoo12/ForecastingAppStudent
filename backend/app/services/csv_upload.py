"""Parsing & validasi berkas CSV data siswa (langkah /uploads/validate) sesuai aturan
di educast-openapi.yaml (lihat description endpoint /schools/me/uploads/validate)."""
import csv
import io

from app.core.errors import ApiError
from app.models.domain_columns import (ALL_KNOWN_COLUMNS, CATEGORY_OPTIONS, DOMAIN_NUMERIC_COLUMNS,
                                        OPSIONAL_WAJIB_COLUMNS, WAJIB_COLUMNS, is_valid_category)

MAX_REJECTIONS_RETURNED = 100


def _detect_delimiter(sample: str) -> str:
    first_line = sample.splitlines()[0] if sample.splitlines() else ""
    return ";" if first_line.count(";") > first_line.count(",") else ","


def parse_csv(text: str) -> tuple[list[str], list[dict[str, str]]]:
    text = text.lstrip("﻿")
    if not text.strip():
        raise ApiError(422, "empty_file", "Belum ada data. Pilih file atau tempel isi CSV.")
    delimiter = _detect_delimiter(text)
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    header = [h.strip() for h in (reader.fieldnames or [])]
    rows = list(reader)
    if not rows:
        raise ApiError(422, "empty_file", "Belum ada data. Pilih file atau tempel isi CSV.")
    return header, rows


def check_header(header: list[str]) -> None:
    missing = [c for c in WAJIB_COLUMNS if c not in header]
    if missing:
        raise ApiError(422, "missing_required_columns",
                        f"Kolom wajib tidak ditemukan: {', '.join(missing)}. "
                        "Nama kolom harus persis (huruf kecil, tanpa spasi).",
                        {"missing": missing})
    unknown = [c for c in header if c not in ALL_KNOWN_COLUMNS]
    if unknown:
        raise ApiError(422, "unknown_columns", f"Kolom tidak dikenali: {', '.join(unknown)}.",
                        {"unknown": unknown})


def _parse_number(raw: str) -> float | None:
    raw = raw.strip().replace(",", ".")
    try:
        return float(raw)
    except ValueError:
        return None


def validate_rows(
    header: list[str], rows: list[dict[str, str]], *, mode: str, school_npsn: str,
    existing_kd_siswa: set[str],
) -> tuple[list[dict], list[dict]]:
    """Kembalikan (valid_rows, rejections). `valid_rows` siap ditulis ke StudentRecord
    (kd_siswa, tahun, lit, num, kd_sekolah, extra)."""
    valid_rows: list[dict] = []
    rejections: list[dict] = []
    seen_in_file: set[str] = set()

    for i, raw_row in enumerate(rows):
        line = i + 2  # header = baris 1
        kd_siswa = (raw_row.get("kd_siswa") or "").strip()

        def reject(code: str, reason: str, column: str | None = None, value: str | None = None):
            rejections.append({"line": line, "kd_siswa": kd_siswa, "code": code, "reason": reason,
                                "column": column, "value": value})

        if not kd_siswa:
            reject("kd_siswa_empty", "kd_siswa wajib diisi")
            continue
        if kd_siswa in seen_in_file:
            reject("kd_siswa_duplicate_in_file", "kd_siswa ganda di dalam berkas ini")
            continue
        if mode == "tambah" and kd_siswa in existing_kd_siswa:
            reject("kd_siswa_exists", "kd_siswa sudah ada (tidak bisa ditambah atau diganti)")
            continue

        tahun_raw = (raw_row.get("tahun") or "").strip()
        if not (tahun_raw.isdigit() and len(tahun_raw) == 4):
            reject("year_invalid", "tahun harus 4 digit", "tahun", tahun_raw)
            continue
        tahun = int(tahun_raw)

        lit = _parse_number(raw_row.get("lit") or "")
        num = _parse_number(raw_row.get("num") or "")
        bad_score_col = None
        if lit is None or not (0 <= (lit or -1) <= 100):
            bad_score_col = "lit"
        elif num is None or not (0 <= (num or -1) <= 100):
            bad_score_col = "num"
        if bad_score_col:
            value = raw_row.get(bad_score_col)
            code = "score_out_of_range" if (lit is not None and num is not None) else "score_missing_or_not_number"
            reject(code, "lit dan num wajib angka 0 sampai 100", bad_score_col, value)
            continue

        kd_sekolah = (raw_row.get("kd_sekolah") or "").strip() or None
        if kd_sekolah and kd_sekolah != school_npsn:
            reject("school_code_mismatch", "kd_sekolah harus sama dengan NPSN sekolah",
                   "kd_sekolah", kd_sekolah)
            continue

        extra: dict = {}
        row_error = None
        for col in header:
            if col in WAJIB_COLUMNS or col in OPSIONAL_WAJIB_COLUMNS:
                continue
            value = (raw_row.get(col) or "").strip()
            if value == "":
                continue
            if col in CATEGORY_OPTIONS:
                if not is_valid_category(col, value):
                    row_error = ("category_invalid", f"Nilai '{value}' tidak dikenali untuk kolom {col}", col, value)
                    break
                extra[col] = value.lower()
            elif col in DOMAIN_NUMERIC_COLUMNS:
                num_val = _parse_number(value)
                if num_val is None:
                    row_error = ("number_invalid", f"Nilai '{value}' bukan angka untuk kolom {col}", col, value)
                    break
                extra[col] = num_val
            else:
                extra[col] = value
        if row_error:
            reject(*row_error)
            continue

        seen_in_file.add(kd_siswa)
        valid_rows.append({
            "kd_siswa": kd_siswa, "tahun": tahun, "lit": lit, "num": num,
            "kd_sekolah": kd_sekolah, "extra": extra,
        })

    return valid_rows, rejections
