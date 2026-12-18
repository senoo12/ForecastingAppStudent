import json
from pathlib import Path

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.core.cache import ttl_cache
from app.models.domain_columns import (CATEGORY_OPTIONS, DOMAIN_A_COLUMNS, DOMAIN_B_COLUMNS,
                                        DOMAIN_C_COLUMNS, DOMAIN_D_COLUMNS,
                                        DOMAIN_D_OPTIONAL_EXTRA_AN, DOMAIN_LAIN_COLUMNS,
                                        DOMAIN_NUMERIC_COLUMNS, OPSIONAL_WAJIB_COLUMNS, WAJIB_COLUMNS)
from app.models.school import Province
from app.models.user import User
from app.schemas.common import ProvinceOut
from app.schemas.meta import ColumnDetail, DataFormat, DomainInfo, OptionalGroup, RequiredColumnInfo
from app.services import katalog

router = APIRouter(tags=["Meta"])

GEOJSON_PATH = Path(__file__).resolve().parents[4] / "app" / "static" / "provinces.geojson"

_CSV_OVERRIDES: dict[str, tuple[str, str]] = {
    "lit": ("Skor kemampuan literasi", "Nilai literasi siswa pada Asesmen Nasional (skala 0–100)."),
    "num": ("Skor kemampuan numerasi", "Nilai numerasi siswa pada Asesmen Nasional (skala 0–100)."),
}

_IDENTIFIER_COLS = {"kd_siswa", "kd_sekolah", "kd_kokab", "tahun"}
_PERCENT_COLS = {
    "proporsi_pendidik_min_s1",
    "proporsi_pendidik_sertifikasi",
    "rasio_pendidik_peserta_didik",
    "rasio_siswa_penerima_pip",
    "pip_recalc",
}
_COUNT_COLS = {
    "jumlah_peserta_didik",
    "jumlah_pendidik",
    "jumlah_r_kelas",
    "jumlah_komp_milik",
    "jumlah_perpus",
    "jumlah_rombel",
    "jumlah_siswa_rombel",
    "jumlah_siswa_penerima_pip",
}


def _values_hint_for(col: str) -> str | None:
    if col == "tahun":
        return "4 digit tahun (mis. 2025)"
    if col == "kd_sekolah":
        return "NPSN 8 digit"
    if col in ("lit", "num"):
        return "Skor 0–100"
    if col in CATEGORY_OPTIONS:
        opts = CATEGORY_OPTIONS[col]
        vals = opts["v2"] if isinstance(opts, dict) else opts
        return " / ".join(vals)
    if col == "daerah_khusus":
        return "Ya / Tidak"
    if col == "wilayah_bagian":
        return "Indonesia Barat / Tengah / Timur"
    if col == "jenis_wilayah":
        return "Kabupaten / Kota"
    if col == "status_wilayah":
        return "Urban (kota) / Rural (desa)"
    if col in _PERCENT_COLS:
        return "Persentase / rasio (0–100%)"
    if col in _COUNT_COLS:
        return "Angka bulat (0 ke atas)"
    if col in DOMAIN_D_COLUMNS or col in DOMAIN_D_OPTIONAL_EXTRA_AN or col == "bcp":
        return "Skor indeks 0–100"
    if col in {"bg7", "bg8", "bg9", "bg10", "bg11", "bg12"}:
        return "Ada / Tidak ada"
    if col in {"bg15", "bg16", "bg17", "bg18", "bg19"}:
        return "Tidak ada s.d. >100 buku"
    if col in {"bg20", "bg21", "bg22", "bg23", "bg24", "bg25"}:
        return "Tidak ada s.d. 3 atau lebih"
    return None


def _column_detail(col: str) -> ColumnDetail:
    info = katalog.info(col)
    if col in _CSV_OVERRIDES:
        label, meaning = _CSV_OVERRIDES[col]
    elif info:
        label, meaning = info["label"], info["arti"]
    else:
        label, meaning = col, "Kolom data Asesmen Nasional / Dapodik."

    if col in _IDENTIFIER_COLS:
        kind = "pengenal"
    elif col in ("lit", "num") or col in DOMAIN_NUMERIC_COLUMNS:
        kind = "angka"
    else:
        kind = "kategori"

    return ColumnDetail(
        column=col,
        label=label,
        meaning=meaning,
        kind=kind,
        actionable=bool(info and info["ubah"]),
        values_hint=_values_hint_for(col),
    )


@router.get("/meta/data-format", response_model=DataFormat)
@ttl_cache(seconds=3600)
async def data_format(_: User = Depends(get_current_user)):
    required_columns = [
        RequiredColumnInfo(column="kd_siswa", meaning="Kode unik siswa",
                            rule="Wajib, tidak boleh ganda di dalam satu berkas"),
        RequiredColumnInfo(column="tahun", meaning="Tahun data", rule="Wajib, 4 digit"),
        RequiredColumnInfo(column="lit dan num", meaning="Skor literasi dan numerasi",
                            rule="Wajib, angka 0 sampai 100 (desimal boleh titik atau koma)"),
        RequiredColumnInfo(column="kd_sekolah", meaning="Kode sekolah (NPSN)",
                            rule="Opsional, harus sama dengan NPSN sekolah bila diisi"),
    ]
    wajib_all = WAJIB_COLUMNS + OPSIONAL_WAJIB_COLUMNS
    domains = [
        DomainInfo(
            key="wajib",
            title="Kolom wajib",
            columns=wajib_all,
            details=[_column_detail(c) for c in wajib_all],
        ),
        DomainInfo(
            key="a",
            title="Profil sekolah dan wilayah",
            columns=DOMAIN_A_COLUMNS,
            details=[_column_detail(c) for c in DOMAIN_A_COLUMNS],
        ),
        DomainInfo(
            key="b",
            title="Sumber daya dan fasilitas",
            columns=DOMAIN_B_COLUMNS,
            details=[_column_detail(c) for c in DOMAIN_B_COLUMNS],
        ),
        DomainInfo(
            key="c",
            title="Latar belakang siswa",
            columns=DOMAIN_C_COLUMNS,
            details=[_column_detail(c) for c in DOMAIN_C_COLUMNS],
        ),
        DomainInfo(
            key="d",
            title="Indikator asesmen dan SES",
            columns=DOMAIN_D_COLUMNS,
            details=[_column_detail(c) for c in DOMAIN_D_COLUMNS],
            optional_groups=[OptionalGroup(
                title="Indikator tambahan Asesmen Nasional (opsional)",
                columns=DOMAIN_D_OPTIONAL_EXTRA_AN,
                details=[_column_detail(c) for c in DOMAIN_D_OPTIONAL_EXTRA_AN],
            )],
        ),
        DomainInfo(
            key="lain",
            title="Kolom lain dan dikecualikan",
            columns=DOMAIN_LAIN_COLUMNS,
            details=[_column_detail(c) for c in DOMAIN_LAIN_COLUMNS],
        ),
    ]
    headers = []
    column_details: dict[str, ColumnDetail] = {}
    for d in domains:
        headers.extend(d.columns)
        for item in d.details:
            column_details[item.column] = item
        for g in d.optional_groups:
            headers.extend(g.columns)
            for item in g.details:
                column_details[item.column] = item
    return DataFormat(
        required_columns=required_columns,
        headers=headers,
        domains=domains,
        categories=CATEGORY_OPTIONS,
        column_details=column_details,
    )


@router.get("/meta/provinces", response_model=list[ProvinceOut])
@ttl_cache(seconds=600)
async def provinces(_: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Province).order_by(Province.name))).scalars().all()
    return rows


@router.get("/meta/provinces/geojson")
@ttl_cache(seconds=3600)
async def provinces_geojson(_: User = Depends(get_current_user)):
    if GEOJSON_PATH.exists():
        data = json.loads(GEOJSON_PATH.read_text())
    else:
        data = {"type": "FeatureCollection", "features": []}
    return Response(content=json.dumps(data), media_type="application/geo+json")
