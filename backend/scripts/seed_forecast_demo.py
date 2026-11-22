"""Seed 5 sekolah demo + data siswa 3 tahun langsung lewat SQL (tanpa lewat endpoint upload),
supaya ada data untuk mencoba halaman Forecast (scope satu sekolah / banyak sekolah / nasional).

Jalankan dari folder backend/:
    source .venv/bin/activate
    python scripts/seed_forecast_demo.py

Aman dijalankan berkali-kali: NPSN sekolah demo tetap (90000001..90000005), baris yang sudah ada
akan diganti (ON CONFLICT DO UPDATE / DELETE+INSERT), bukan ditambah dobel.
"""
import asyncio
import json
import random
import uuid

from sqlalchemy import text

from app.db.session import engine

random.seed(42)

YEARS = [2021, 2022, 2023]
STUDENTS_PER_YEAR = 25

SCHOOLS = [
    {"npsn": "90000001", "name": "SMA Negeri Demo 1", "jenjang": "SMA", "status": "negeri",
     "province": "DKI Jakarta", "region": "Jakarta Selatan", "trend": +3.0, "base_lit": 62, "base_num": 55},
    {"npsn": "90000002", "name": "SMA Negeri Demo 2", "jenjang": "SMA", "status": "negeri",
     "province": "Jawa Barat", "region": "Bandung", "trend": +1.0, "base_lit": 58, "base_num": 52},
    {"npsn": "90000003", "name": "SMK Swasta Demo 3", "jenjang": "SMK", "status": "swasta",
     "province": "Jawa Timur", "region": "Surabaya", "trend": -2.0, "base_lit": 50, "base_num": 48},
    {"npsn": "90000004", "name": "MA Swasta Demo 4", "jenjang": "MA", "status": "swasta",
     "province": "Sumatera Utara", "region": "Medan", "trend": +0.5, "base_lit": 54, "base_num": 50},
    {"npsn": "90000005", "name": "SMA Negeri Demo 5", "jenjang": "SMA", "status": "negeri",
     "province": "Sulawesi Selatan", "region": "Makassar", "trend": -0.5, "base_lit": 56, "base_num": 53},
]

JENIS_SEK = {"SMA": "sma", "SMK": "smk", "MA": "ma"}


def extra_for(jenjang: str, status: str) -> dict:
    """Beberapa kolom domain A/B/D supaya fitur model tidak kosong semua (lihat
    app/models/domain_columns.py). Nilai lain dibiarkan hilang -> model memakai median/'unknown'."""
    return {
        # domain A
        "jenis_sek": JENIS_SEK[jenjang],
        "sts_sek": status,
        "kurikulum": "kurikulum merdeka",
        "daerah_khusus": "tidak",
        "jenis_wilayah": "perkotaan",
        "status_wilayah": "non-3t",
        # domain B
        "proporsi_pendidik_min_s1": round(random.uniform(0.75, 0.98), 3),
        "proporsi_pendidik_sertifikasi": round(random.uniform(0.4, 0.85), 3),
        "jumlah_peserta_didik": random.randint(250, 900),
        "jumlah_pendidik": random.randint(20, 60),
        "ketersediaan_internet": "ada",
        "ketersediaan_listrik": "ada",
        "jumlah_r_kelas": random.randint(9, 27),
        "jumlah_perpus": 1,
        # domain D (agregat iklim/akreditasi/SES)
        "ses_siswa": round(random.uniform(-1.0, 1.0), 3),
        "ses_sekolah": round(random.uniform(-1.0, 1.0), 3),
        "iasp": round(random.uniform(60, 95), 2),
    }


async def seed():
    async with engine.begin() as conn:
        province_rows = (await conn.execute(text("SELECT id, name FROM provinces"))).fetchall()
        province_id_by_name = {name: pid for pid, name in province_rows}

        school_ids: dict[str, uuid.UUID] = {}
        for s in SCHOOLS:
            province_id = province_id_by_name.get(s["province"])
            school_id = uuid.uuid4()
            school_ids[s["npsn"]] = school_id
            row = (await conn.execute(
                text("""
                    INSERT INTO schools (id, npsn, name, jenjang, status, province_id, region, data_version)
                    VALUES (:id, :npsn, :name, :jenjang, :status, :province_id, :region, 0)
                    ON CONFLICT (npsn) DO UPDATE SET
                        name = EXCLUDED.name, jenjang = EXCLUDED.jenjang, status = EXCLUDED.status,
                        province_id = EXCLUDED.province_id, region = EXCLUDED.region,
                        data_version = schools.data_version + 1
                    RETURNING id
                """),
                {"id": school_id, "npsn": s["npsn"], "name": s["name"], "jenjang": s["jenjang"],
                 "status": s["status"], "province_id": province_id, "region": s["region"]},
            )).fetchone()
            school_ids[s["npsn"]] = row[0]  # id sebenarnya (bisa beda dari school_id baru kalau sudah ada)

        for s in SCHOOLS:
            sid = school_ids[s["npsn"]]
            await conn.execute(text("DELETE FROM student_records WHERE school_id = :sid"), {"sid": sid})

            rows = []
            for yi, year in enumerate(YEARS):
                for i in range(STUDENTS_PER_YEAR):
                    lit = max(0, min(100, s["base_lit"] + s["trend"] * yi + random.uniform(-6, 6)))
                    num = max(0, min(100, s["base_num"] + s["trend"] * yi + random.uniform(-6, 6)))
                    rows.append({
                        "id": uuid.uuid4(),
                        "school_id": sid,
                        "kd_siswa": f"{s['npsn']}-{year}-{i:03d}",
                        "tahun": year,
                        "lit": round(lit, 2),
                        "num": round(num, 2),
                        "kd_sekolah": s["npsn"],
                        "extra": json.dumps(extra_for(s["jenjang"], s["status"])),
                    })

            await conn.execute(
                text("""
                    INSERT INTO student_records (id, school_id, kd_siswa, tahun, lit, num, kd_sekolah, extra)
                    VALUES (:id, :school_id, :kd_siswa, :tahun, :lit, :num, :kd_sekolah, CAST(:extra AS JSONB))
                """),
                rows,
            )
            print(f"  {s['name']} ({s['npsn']}): {len(rows)} baris siswa, tahun {YEARS[0]}-{YEARS[-1]}")

    print(f"\nSelesai. {len(SCHOOLS)} sekolah demo siap dipakai di halaman Forecast (cari namanya di Cari Sekolah / Banyak sekolah).")


if __name__ == "__main__":
    asyncio.run(seed())
