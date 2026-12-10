"""Daftar kolom per domain data siswa, dipakai oleh endpoint /meta/data-format,
validasi unggahan CSV, dan tampilan detail per domain.

Nilai kategori yang diizinkan (`CATEGORY_OPTIONS`) hanya memuat kolom yang disebut
eksplisit di spesifikasi; kolom survei lain (bg1..bg25) menerima string apa pun
karena daftar pilihan resminya tidak didefinisikan di spesifikasi OpenAPI.
"""

WAJIB_COLUMNS = ["kd_siswa", "tahun", "lit", "num"]
OPSIONAL_WAJIB_COLUMNS = ["kd_sekolah"]

DOMAIN_A_COLUMNS = [
    "jenis_sek", "sts_sek", "kurikulum", "daerah_khusus",
    "kd_kokab", "wilayah_bagian", "jenis_wilayah", "status_wilayah",
]

DOMAIN_B_COLUMNS = [
    "proporsi_pendidik_min_s1", "proporsi_pendidik_sertifikasi", "jumlah_peserta_didik",
    "jumlah_pendidik", "rasio_pendidik_peserta_didik", "jumlah_r_kelas",
    "ketersediaan_internet", "ketersediaan_listrik", "jumlah_komp_milik", "jumlah_perpus",
    "jumlah_rombel", "jumlah_siswa_rombel", "jumlah_siswa_penerima_pip", "rasio_siswa_penerima_pip",
]

DOMAIN_C_COLUMNS = [f"bg{i}" for i in range(1, 26) if i not in (13, 14)]  # bg13, bg14 dikecualikan

DOMAIN_D_COLUMNS = [
    "ses_siswa", "ach", "ain", "akc", "bul", "caf", "dib", "dic", "die", "ecp", "enp", "eqc",
    "eqr", "esa", "esv", "isb", "itb", "kkg", "occ", "pbr", "pbu", "pcp", "pkg", "plit", "pmu",
    "pnum", "pot", "psa", "psv", "rkg", "rpi", "saf", "sbu", "skg", "tas", "toc", "tor", "tsc",
    "wel", "ses_sekolah", "iasp",
]
DOMAIN_D_OPTIONAL_EXTRA_AN = ["spab_1", "spab_2", "spab_3", "nkre"]  # kolom opsional, hanya muncul bila terisi

DOMAIN_LAIN_COLUMNS = ["pendidikan_sederajat", "pip_recalc", "bcp"]

DOMAIN_NUMERIC_COLUMNS = set(DOMAIN_B_COLUMNS) | set(DOMAIN_D_COLUMNS) | set(DOMAIN_D_OPTIONAL_EXTRA_AN) \
    | {"pip_recalc", "bcp"} | {"jumlah_peserta_didik", "jumlah_pendidik"}
DOMAIN_NUMERIC_COLUMNS -= {"ketersediaan_internet", "ketersediaan_listrik"}

CATEGORY_OPTIONS: dict[str, list[str] | dict[str, list[str]]] = {
    "sts_sek": ["negeri", "swasta"],
    "jenis_sek": {
        "v1": ["sma", "smk", "ma"],
        "v2": ["sma", "smk", "ma", "paket c", "pps ulya", "smagk", "smtk"],
    },
    "kurikulum": {
        "v1": ["kurikulum 2013", "kurikulum merdeka"],
        "v2": ["kurikulum 2013", "kurikulum merdeka", "kurikulum darurat"],
    },
    "ketersediaan_internet": ["ada", "tidak ada"],
    "ketersediaan_listrik": ["ada", "tidak ada"],
}

ALL_OPTIONAL_COLUMNS = (
    DOMAIN_A_COLUMNS + DOMAIN_B_COLUMNS + DOMAIN_C_COLUMNS + DOMAIN_D_COLUMNS
    + DOMAIN_D_OPTIONAL_EXTRA_AN + DOMAIN_LAIN_COLUMNS
)
ALL_KNOWN_COLUMNS = set(WAJIB_COLUMNS) | set(OPSIONAL_WAJIB_COLUMNS) | set(ALL_OPTIONAL_COLUMNS)

DOMAIN_COLUMN_MAP = {
    "wajib": WAJIB_COLUMNS,
    "a": DOMAIN_A_COLUMNS,
    "b": DOMAIN_B_COLUMNS,
    "c": DOMAIN_C_COLUMNS,
    "d": DOMAIN_D_COLUMNS + DOMAIN_D_OPTIONAL_EXTRA_AN,
    "lain": DOMAIN_LAIN_COLUMNS,
}


def is_valid_category(column: str, value: str) -> bool:
    opts = CATEGORY_OPTIONS.get(column)
    if opts is None:
        return True  # kolom kategori tanpa daftar resmi: tidak divalidasi nilainya
    value_l = value.strip().lower()
    if isinstance(opts, dict):
        return any(value_l == v.lower() for vs in opts.values() for v in vs)
    return any(value_l == v.lower() for v in opts)
