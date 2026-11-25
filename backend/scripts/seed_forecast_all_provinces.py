"""Seed data sekolah + siswa untuk SEMUA provinsi (minimal 5 sekolah per provinsi), lalu
jalankan forecast untuk tiap sekolah supaya halaman Peta Wilayah / Analisis & Prediksi di
sisi Kemendikbud (yang membaca ForecastResult, bukan student_records langsung) punya data
di setiap provinsi.

Jalankan dari folder backend/:
    source .venv/bin/activate
    python scripts/seed_forecast_all_provinces.py

Aman dijalankan berkali-kali untuk bagian sekolah & data siswa (NPSN demo dihitung dari
province_id + urutan sekolah, jadi tetap sama; baris yang sudah ada diganti, bukan ditambah
dobel). Bagian forecast selalu membuat satu ForecastRun baru (scope=schools) yang akan
dipakai sebagai hasil "terbaru" di /analytics/provinces (run lama tetap ada di tabel tapi
tidak lagi dipakai, karena endpoint tersebut mengambil ForecastResult terbaru per sekolah).
"""
import asyncio
import json
import random
import uuid

from sqlalchemy import select, text

from app.core.config import settings
from app.db.session import SessionLocal, engine
from app.models.forecast_model import ForecastModelMeta
from app.models.school import School
from app.models.student import StudentRecord
from app.services import forecast_engine
from app.services.registry import registry

random.seed(7)

SCHOOLS_PER_PROVINCE = 5
YEARS = [2021, 2022, 2023]
STUDENTS_PER_YEAR = 20
MODEL_KEY = "E_sel"  # model default aplikasi (lihat Settings.default_model_id), RMSE validasi terbaik

JENJANG_OPTIONS = ["SMA", "SMK", "MA"]
STATUS_OPTIONS = ["negeri", "swasta"]
JENIS_SEK = {"SMA": "sma", "SMK": "smk", "MA": "ma"}
WILAYAH_OPTIONS = ["perkotaan", "pedesaan"]


def extra_for(jenjang: str, status: str, jenis_wilayah: str) -> dict:
    """Beberapa kolom domain A/B/D supaya fitur model tidak kosong semua (lihat
    app/models/domain_columns.py). Nilai lain dibiarkan hilang -> model memakai median/'unknown'."""
    return {
        # domain A
        "jenis_sek": JENIS_SEK[jenjang],
        "sts_sek": status,
        "kurikulum": "kurikulum merdeka",
        "daerah_khusus": "tidak",
        "jenis_wilayah": jenis_wilayah,
        "status_wilayah": "non-3t",
        # domain B
        "proporsi_pendidik_min_s1": round(random.uniform(0.6, 0.98), 3),
        "proporsi_pendidik_sertifikasi": round(random.uniform(0.3, 0.9), 3),
        "jumlah_peserta_didik": random.randint(150, 900),
        "jumlah_pendidik": random.randint(12, 60),
        "ketersediaan_internet": random.choice(["ada", "ada", "ada", "tidak"]),
        "ketersediaan_listrik": "ada",
        "jumlah_r_kelas": random.randint(6, 27),
        "jumlah_perpus": random.choice([0, 1, 1]),
        # domain D (agregat iklim/akreditasi/SES)
        "ses_siswa": round(random.uniform(-1.5, 1.5), 3),
        "ses_sekolah": round(random.uniform(-1.5, 1.5), 3),
        "iasp": round(random.uniform(45, 97), 2),
    }


def schools_for_province(province_id: int, province_name: str) -> list[dict]:
    out = []
    for i in range(1, SCHOOLS_PER_PROVINCE + 1):
        jenjang = JENJANG_OPTIONS[(province_id + i) % len(JENJANG_OPTIONS)]
        status = STATUS_OPTIONS[(province_id + i) % len(STATUS_OPTIONS)]
        # sebaran skor dasar dibuat beragam antar provinsi & sekolah supaya kategori di peta bervariasi
        base_lit = max(30, min(92, 40 + ((province_id * 7 + i * 11) % 55) + random.uniform(-4, 4)))
        base_num = max(30, min(92, 38 + ((province_id * 5 + i * 13) % 50) + random.uniform(-4, 4)))
        trend = random.uniform(-2.5, 2.5)
        npsn = f"{90_000_000 + province_id * 100 + i:08d}"
        out.append({
            "npsn": npsn,
            "name": f"{jenjang} Negeri/Swasta Demo {province_name} {i}",
            "jenjang": jenjang,
            "status": status,
            "province_id": province_id,
            "region": province_name,
            "base_lit": base_lit,
            "base_num": base_num,
            "trend": trend,
        })
    return out


async def seed_schools_and_records() -> list[str]:
    """Upsert sekolah + data siswa lewat SQL mentah (lebih cepat untuk ratusan sekolah).
    Mengembalikan daftar NPSN yang baru saja diisi.

    Memakai SATU koneksi untuk seluruh skrip (bukan buka-koneksi-baru per query/provinsi):
    tiap koneksi baru ke Neon kena biaya handshake TLS ~1-8 detik dari lingkungan ini,
    sedangkan query berikutnya lewat koneksi yang sama ~0.2-0.3 detik. Tiap provinsi tetap
    commit terpisah (satu transaksi per provinsi, bukan satu transaksi raksasa untuk
    semuanya) supaya tidak kena koneksi yang diputus di tengah jalan saat transaksi
    berjalan lama."""
    all_npsns: list[str] = []
    async with engine.connect() as conn:
        province_rows = (await conn.execute(text("SELECT id, name FROM provinces ORDER BY id"))).fetchall()
        await conn.commit()  # tutup transaksi auto-begin dari SELECT di atas
        if not province_rows:
            raise SystemExit("Tabel provinces kosong. Jalankan server sekali dulu (init_db mengisi seed provinsi).")

        for pid, pname in province_rows:
            schools = schools_for_province(pid, pname)
            all_npsns.extend(s["npsn"] for s in schools)

            # Satu statement multi-row (bukan executemany list-of-dict): asyncpg tidak
            # mengembalikan baris RETURNING untuk executemany, jadi param tiap baris
            # diberi akhiran angka (:id0, :npsn0, :id1, ...) dan digabung di VALUES.
            values_sql, params = [], {}
            for i, s in enumerate(schools):
                values_sql.append(f"(:id{i}, :npsn{i}, :name{i}, :jenjang{i}, :status{i}, "
                                   f":province_id{i}, :region{i}, 0)")
                params.update({
                    f"id{i}": uuid.uuid4(), f"npsn{i}": s["npsn"], f"name{i}": s["name"],
                    f"jenjang{i}": s["jenjang"], f"status{i}": s["status"],
                    f"province_id{i}": s["province_id"], f"region{i}": s["region"],
                })
            school_ids = (await conn.execute(
                text(f"""
                    INSERT INTO schools (id, npsn, name, jenjang, status, province_id, region, data_version)
                    VALUES {', '.join(values_sql)}
                    ON CONFLICT (npsn) DO UPDATE SET
                        name = EXCLUDED.name, jenjang = EXCLUDED.jenjang, status = EXCLUDED.status,
                        province_id = EXCLUDED.province_id, region = EXCLUDED.region,
                        data_version = schools.data_version + 1
                    RETURNING npsn, id
                """),
                params,
            )).all()
            school_id_by_npsn = {npsn: sid for npsn, sid in school_ids}

            await conn.execute(
                text("DELETE FROM student_records WHERE school_id = ANY(:sids)"),
                {"sids": list(school_id_by_npsn.values())},
            )

            jenis_wilayah = WILAYAH_OPTIONS[pid % len(WILAYAH_OPTIONS)]
            rows = []
            for s in schools:
                sid = school_id_by_npsn[s["npsn"]]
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
                            "extra": json.dumps(extra_for(s["jenjang"], s["status"], jenis_wilayah)),
                        })
            await conn.execute(
                text("""
                    INSERT INTO student_records (id, school_id, kd_siswa, tahun, lit, num, kd_sekolah, extra)
                    VALUES (:id, :school_id, :kd_siswa, :tahun, :lit, :num, :kd_sekolah, CAST(:extra AS JSONB))
                """),
                rows,
            )
            await conn.commit()
            print(f"  {pname}: {SCHOOLS_PER_PROVINCE} sekolah diisi.")

    return all_npsns


async def run_forecasts(npsns: list[str]) -> None:
    """Jalankan model forecast untuk tiap sekolah yang baru diisi dan simpan sebagai satu
    ForecastRun (scope=schools), supaya /analytics/provinces & /analytics/overview punya data."""
    registry.load_all(settings.models_dir)
    if MODEL_KEY not in registry.models:
        raise SystemExit(f"Model '{MODEL_KEY}' tidak termuat dari {settings.models_dir}. "
                          "Pastikan file ft_{MODEL_KEY}.pt dan prep_{MODEL_KEY}.pkl ada.")

    async with SessionLocal() as db:
        model_meta = (await db.execute(
            select(ForecastModelMeta).where(ForecastModelMeta.key == MODEL_KEY)
        )).scalar_one_or_none()
        if model_meta is None:
            raise SystemExit(f"ForecastModelMeta key='{MODEL_KEY}' tidak ada di DB. Jalankan server sekali dulu "
                              "(init_db mengisi seed model).")

        schools = (await db.execute(select(School).where(School.npsn.in_(npsns)))).scalars().all()
        records_by_school: dict[uuid.UUID, list[StudentRecord]] = {}
        for r in (await db.execute(
            select(StudentRecord).where(StudentRecord.school_id.in_([s.id for s in schools]))
        )).scalars().all():
            records_by_school.setdefault(r.school_id, []).append(r)

        results, warnings_all = [], []
        for school in schools:
            records = records_by_school.get(school.id, [])
            try:
                result, warnings = forecast_engine.build_result_for_school(records, model_meta, school)
            except Exception as e:
                print(f"  lewati {school.name} ({school.npsn}): {e}")
                continue
            results.append((result, school))
            warnings_all.extend(warnings)

        if not results:
            raise SystemExit("Tidak ada hasil forecast yang berhasil dibuat.")

        target_year = max(result.target_year for result, _ in results)
        source_rows = sum(len(records_by_school.get(school.id, [])) for _, school in results)
        data_versions = {str(school.id): school.data_version for _, school in results}

        run = forecast_engine.make_run(
            scope="schools", model_meta=model_meta, owner_school_id=None, created_by=None,
            target_year=target_year, source_rows=source_rows,
            warnings=sorted(set(warnings_all)), data_versions=data_versions,
        )
        db.add(run)
        for result, _ in results:
            result.run_id = run.id
            db.add(result)
        await db.commit()
        print(f"\n{len(results)} hasil forecast disimpan dalam run {run.id} (model {MODEL_KEY}, "
              f"target tahun {target_year}).")


async def main():
    print("Mengisi sekolah & data siswa untuk tiap provinsi...")
    npsns = await seed_schools_and_records()
    print(f"\nTotal sekolah terisi: {len(npsns)}.")
    print("Menjalankan forecast untuk tiap sekolah...")
    await run_forecasts(npsns)
    print("\nSelesai. Cek halaman Peta Wilayah / Analisis & Prediksi di sisi Kemendikbud.")


if __name__ == "__main__":
    asyncio.run(main())
