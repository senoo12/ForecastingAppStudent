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
                                        OPSIONAL_WAJIB_COLUMNS, WAJIB_COLUMNS)
from app.models.school import Province
from app.models.user import User
from app.schemas.common import ProvinceOut
from app.schemas.meta import DataFormat, DomainInfo, OptionalGroup, RequiredColumnInfo

router = APIRouter(tags=["Meta"])

GEOJSON_PATH = Path(__file__).resolve().parents[4] / "app" / "static" / "provinces.geojson"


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
    domains = [
        DomainInfo(key="wajib", title="Kolom wajib", columns=WAJIB_COLUMNS + OPSIONAL_WAJIB_COLUMNS),
        DomainInfo(key="a", title="Profil sekolah dan wilayah", columns=DOMAIN_A_COLUMNS),
        DomainInfo(key="b", title="Sumber daya dan fasilitas", columns=DOMAIN_B_COLUMNS),
        DomainInfo(key="c", title="Latar belakang siswa", columns=DOMAIN_C_COLUMNS),
        DomainInfo(key="d", title="Indikator asesmen dan SES", columns=DOMAIN_D_COLUMNS,
                   optional_groups=[OptionalGroup(title="EXTRA_AN (opsional)",
                                                   columns=DOMAIN_D_OPTIONAL_EXTRA_AN)]),
        DomainInfo(key="lain", title="Kolom lain dan dikecualikan", columns=DOMAIN_LAIN_COLUMNS),
    ]
    headers = []
    for d in domains:
        headers.extend(d.columns)
        for g in d.optional_groups:
            headers.extend(g.columns)
    return DataFormat(required_columns=required_columns, headers=headers, domains=domains,
                      categories=CATEGORY_OPTIONS)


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
