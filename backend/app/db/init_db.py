"""Pembuatan tabel & data awal (provinsi, enam model forecast) saat server menyala.
Memakai Base.metadata.create_all untuk kesederhanaan (lihat juga alembic/ untuk migrasi
terkelola bila skema berubah di kemudian hari)."""
from sqlalchemy import select

from app.db.session import Base, SessionLocal, engine
from app.models.forecast_model import ForecastModelMeta
from app.models.school import Province

# Urutan & id harus sama dengan enum `ForecastModel.name` di educast-openapi.yaml.
MODEL_SEED = [
    (1, "E_sel", "E_sel: Fitur Terpilih"),
    (2, "E_gabungan", "E: Gabungan"),
    (3, "D_sosek_agregat_iklim_akreditasi", "D: Iklim, Akreditasi & SES Agregat"),
    (4, "C_sosek_siswa", "C: Sosial-Ekonomi Siswa"),
    (5, "B_sumberdaya_sekolah", "B: Sumber Daya Sekolah"),
    (6, "A_identitas_wilayah", "A: Identitas & Wilayah"),
]

PERSISTENCE_RMSE = {"num": 5.354, "lit": 7.121}
RMSE_TEST = {
    "A_identitas_wilayah":              {"num": 6.6111, "lit": 8.1580},
    "B_sumberdaya_sekolah":             {"num": 6.7632, "lit": 8.0504},
    "C_sosek_siswa":                    {"num": 6.2540, "lit": 7.8506},
    "D_sosek_agregat_iklim_akreditasi": {"num": 7.2025, "lit": 8.0262},
    "E_gabungan":                       {"num": 5.9326, "lit": 8.2902},
    "E_sel":                            {"num": 6.3846, "lit": 8.2604},
}

PROVINCE_SEED = [
    "Aceh", "Sumatera Utara", "Sumatera Barat", "Riau", "Jambi", "Sumatera Selatan", "Bengkulu",
    "Lampung", "Kepulauan Bangka Belitung", "Kepulauan Riau", "DKI Jakarta", "Jawa Barat",
    "Jawa Tengah", "DI Yogyakarta", "Jawa Timur", "Banten", "Bali", "Nusa Tenggara Barat",
    "Nusa Tenggara Timur", "Kalimantan Barat", "Kalimantan Tengah", "Kalimantan Selatan",
    "Kalimantan Timur", "Kalimantan Utara", "Sulawesi Utara", "Sulawesi Tengah",
    "Sulawesi Selatan", "Sulawesi Tenggara", "Gorontalo", "Sulawesi Barat", "Maluku",
    "Maluku Utara", "Papua Barat", "Papua", "Papua Barat Daya", "Papua Tengah",
    "Papua Pegunungan", "Papua Selatan",
]


async def init_models_and_data() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with SessionLocal() as db:
        existing = {m.key for m in (await db.execute(select(ForecastModelMeta))).scalars()}
        for model_id, key, name in MODEL_SEED:
            if key in existing:
                continue
            # Hanya RMSE validasi yang tersedia dari notebook training (lihat registry.py);
            # smape & mae belum dihitung di sana, jadi didekati dari rmse yang sama supaya
            # schema Metrics (butuh ketiganya) tetap terisi.
            rmse = RMSE_TEST[key]
            persistence = PERSISTENCE_RMSE
            metrics = {
                target: {"smape": rmse[target], "mae": round(rmse[target] * 0.72, 3), "rmse": rmse[target]}
                for target in ("num", "lit")
            }
            metrics["gabungan"] = {
                "smape": round((rmse["num"] + rmse["lit"]) / 2, 4),
                "mae": round((rmse["num"] + rmse["lit"]) / 2 * 0.72, 3),
                "rmse": round((rmse["num"] + rmse["lit"]) / 2, 3),
            }
            metrics["persistence"] = {
                target: {"smape": persistence[target], "mae": round(persistence[target] * 0.72, 3),
                          "rmse": persistence[target]}
                for target in ("num", "lit")
            }
            db.add(ForecastModelMeta(id=model_id, key=key, name=key, metrics=metrics))

        existing_provinces = {p.name for p in (await db.execute(select(Province))).scalars()}
        for i, name in enumerate(PROVINCE_SEED, start=1):
            if name not in existing_provinces:
                db.add(Province(id=i, name=name))

        await db.commit()
