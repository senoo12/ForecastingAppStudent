"""Label tampilan & pengelompokan field untuk frontend.

Terjemahan nama kolom ke bahasa awam kini dikelola di `katalog.py` (sumber: Ketentuan_Kolom.xlsx).
File ini hanya mempertahankan dua fungsi lama (`label_for`, `group_for`) agar registry.py tidak berubah."""
from app.services import katalog

_IDENTITAS = {"jenis_sek", "sts_sek", "kurikulum", "daerah_khusus", "kd_kokab",
              "wilayah_bagian", "jenis_wilayah", "status_wilayah"}
_SUMBER_DAYA = {
    "proporsi_pendidik_min_s1", "proporsi_pendidik_sertifikasi", "jumlah_peserta_didik",
    "jumlah_pendidik", "rasio_pendidik_peserta_didik", "jumlah_r_kelas",
    "jumlah_komp_milik", "jumlah_perpus", "jumlah_rombel", "jumlah_siswa_rombel",
    "jumlah_siswa_penerima_pip", "rasio_siswa_penerima_pip",
    "ketersediaan_internet", "ketersediaan_listrik",
}


def label_for(name: str) -> str:
    return katalog.label(name)


def group_for(name: str) -> str:
    k = katalog.kunci(name)
    if name in ("num_lag1", "lit_lag1"):
        return "Skor tahun sebelumnya"
    if k in _IDENTITAS:
        return "Identitas & wilayah"
    if k in _SUMBER_DAYA:
        return "Sumber daya sekolah"
    if k.startswith("bg"):
        return "Latar belakang siswa (survei)"
    return "Iklim sekolah & indikator survei"
