"""Katalog indikator EduCast: satu sumber kebenaran untuk menerjemahkan nama kolom teknis
(mis. `saf__lag1`, `bg7__lag1`) menjadi bahasa awam, dan untuk menyusun rekomendasi.

Sumber isi: `Ketentuan_Kolom.xlsx` (kamus data resmi) dan `Rangkuman_Paper_Rekomendasi_EduCast.docx`
(pemetaan bukti). Terjemahan awam dan tema DISUSUN TIM; bukan bagian dari kamus resmi.

Tiap entri:
  label  : nama untuk orang awam (satu baris)
  arti   : penjelasan satu kalimat, apa yang diukur
  tema   : kunci ke TEMA (menentukan pengelompokan rekomendasi)
  ubah   : True bila sekolah dapat memengaruhi indikator ini lewat tindakan sendiri
  arah   : "naik"  = semakin tinggi semakin baik
           "?"     = arah baik/buruk BELUM tertulis di kamus data (perlu konfirmasi tim)
           "konteks" = bukan sesuatu yang dinilai baik/buruk
"""
import re


# --------------------------------------------------------------------------------------
# Tema rekomendasi + bukti dari paper (nomor mengikuti Rangkuman_Paper_Rekomendasi_EduCast)
# --------------------------------------------------------------------------------------
BUKTI = {
    1: dict(
        rujukan="Deviana, Puri & Saffana (2025), Journal of Nusantara Education",
        jenjang="SMA", jenis="Studi korelasional, 6.553 siswa (Rapor Pendidikan 2023)", kekuatan="sedang",
        temuan="Siswa yang merasa aman di sekolah cenderung punya literasi lebih tinggi. Program sekolah tentang "
               "penyalahgunaan zat berkaitan dengan rasa aman, tetapi besar pengaruhnya sangat kecil."),
    2: dict(
        rujukan="Samara dkk. (2021), Int. J. Environmental Research and Public Health",
        jenjang="Umum (bukan data Indonesia)", jenis="Meta-analisis 11 studi, 257 ribu anak dan remaja",
        kekuatan="sedang",
        temuan="Anak yang menjadi korban perundungan cenderung capaian akademiknya lebih rendah dan kurang "
               "termotivasi."),
    3: dict(
        rujukan="Susanti dkk. (2023), ADBI Working Paper 1392",
        jenjang="SD kelas 3-4, hanya numerasi", jenis="Uji coba 8 minggu di 25 sekolah, tanpa kelompok pembanding",
        kekuatan="lemah-sedang",
        temuan="Pembelajaran kelompok berdasarkan level numerasi, dengan kepala sekolah terlatih, diikuti "
               "peningkatan numerasi dasar."),
    4: dict(
        rujukan="Adem dkk. (2024), Prosiding ICCIE 2023",
        jenjang="SD, satu kabupaten", jenis="Korelasi; saran penulis belum diuji", kekuatan="lemah",
        temuan="Anak dengan status sosial-ekonomi rendah cenderung berskor lebih rendah; penulis menyarankan "
               "penilaian awal oleh guru dan pembelajaran bermakna di luar jam sekolah."),
    7: dict(
        rujukan="Bari dkk. (2025), SHEs: Conference Series",
        jenjang="SD", jenis="Observasional, 2.729 guru", kekuatan="lemah-sedang",
        temuan="Siswa dari guru yang menamatkan pelatihan mandiri cenderung punya skor literasi dan numerasi "
               "sedikit lebih tinggi (efek kecil)."),
    8: dict(
        rujukan="Nisak dkk. (2025), Pendas",
        jenjang="SMA", jenis="Studi kasus kualitatif di 2 sekolah berprestasi", kekuatan="lemah",
        temuan="Sekolah dengan skor literasi-numerasi tertinggi membentuk tim literasi, menyediakan pojok baca dan "
               "perpustakaan, serta memasukkan literasi-numerasi ke dalam pembelajaran. Tidak membuktikan sebab-akibat."),
    9: dict(
        rujukan="Aji (2023), tesis S2 UGM (hanya abstrak)",
        jenjang="Tidak tertulis, perdesaan, 38 sekolah", jenis="Regresi OLS, sampel kecil", kekuatan="lemah",
        temuan="Kepala sekolah yang melakukan supervisi akademik berkaitan dengan skor literasi dan numerasi "
               "yang lebih tinggi."),
    10: dict(
        rujukan="Meriyanti & Jasmina (2022), Jurnal Perencanaan Pembangunan",
        jenjang="SMP, data tingkat kabupaten/kota 2018", jenis="Regresi OLS tingkat daerah", kekuatan="sangat lemah",
        temuan="Ketersediaan komputer di sekolah berkaitan positif dengan capaian, sedangkan internet dan listrik "
               "sekolah tidak signifikan. Penulis menduga fasilitas belum dimanfaatkan optimal."),
}

TEMA = {
    "iklim_aman": dict(
        judul="Perkuat rasa aman dan cegah kekerasan di sekolah",
        ringkas="rasa aman dan pencegahan kekerasan",
        bukti=[1, 2]),
    "pembelajaran": dict(
        judul="Perkuat cara mengajar di kelas",
        ringkas="kualitas pembelajaran di kelas",
        bukti=[3, 8]),
    "guru": dict(
        judul="Perkuat pendampingan dan kompetensi guru",
        ringkas="pendampingan dan kompetensi guru",
        bukti=[7, 8, 9]),
    "sarpras": dict(
        judul="Pastikan sarana sekolah dipakai untuk belajar",
        ringkas="pemanfaatan sarana sekolah",
        bukti=[10]),
    "sosek": dict(
        judul="Dukung siswa yang kurang terfasilitasi belajar di rumah",
        ringkas="dukungan belajar bagi siswa dari keluarga kurang mampu",
        bukti=[3, 4]),
    "inklusi": dict(
        judul="Perkuat iklim inklusif dan toleransi",
        ringkas="iklim inklusif dan toleransi",
        bukti=[]),
    "konteks": dict(judul="Faktor konteks", ringkas="faktor konteks", bukti=[]),
    "skor_lalu": dict(judul="Capaian tahun lalu", ringkas="capaian tahun lalu", bukti=[]),
}

# Pekerjaan orang tua (pilihan bg5/bg6). Di model, tiap pilihan menjadi satu kolom proporsi siswa (bg5_A ... bg5_N).
PEKERJAAN = {
    "a": "tidak bekerja / mengurus rumah tangga / serabutan", "b": "pensiunan", "c": "anggota TNI/Polri",
    "d": "perwira TNI/Polri", "e": "buruh, sopir, petugas keamanan, atau karyawan usaha kecil",
    "f": "pekerja mandiri berketerampilan khusus", "g": "tenaga pemasaran", "h": "pekerja administratif",
    "i": "manajer atau pimpinan", "j": "profesional (guru, dokter, insinyur, dsb.)",
    "k": "anggota legislatif atau kepala daerah", "l": "pemilik usaha kecil", "m": "pemilik perusahaan besar",
    "n": "tidak diketahui"}


def _e(label, arti, tema, ubah=True, arah="naik"):
    return dict(label=label, arti=arti, tema=tema, ubah=ubah, arah=arah)


K = {
    # ---- pengenal & waktu (kolom wajib data siswa) ----
    "kd_siswa": _e("Kode unik siswa", "Pengenal unik untuk setiap siswa dalam berkas data.", "konteks", False, "konteks"),
    "kd_sekolah": _e("Kode sekolah (NPSN)", "Nomor Pokok Sekolah Nasional (8 digit) sebagai pengenal satuan pendidikan.", "konteks", False, "konteks"),
    "tahun": _e("Tahun data", "Tahun pelaksanaan Asesmen Nasional / Rapor Pendidikan (4 digit).", "konteks", False, "konteks"),

    # ---- skor tahun lalu & sub-kompetensi ----
    "num": _e("Capaian numerasi tahun lalu", "Skor numerasi sekolah pada tahun data terakhir. Di model berperan sebagai pembanding capaian; secara makna, makin tinggi makin baik.", "skor_lalu", False, "konteks"),
    "lit": _e("Capaian literasi tahun lalu", "Skor literasi sekolah pada tahun data terakhir. Di model berperan sebagai pembanding capaian; secara makna, makin tinggi makin baik.", "skor_lalu", False, "konteks"),
    "num_alj": _e("Numerasi: domain Aljabar", "Kemampuan siswa menggunakan konsep dan prosedur aljabar untuk menyelesaikan masalah sehari-hari.", "konteks", False, "konteks"),
    "num_geo": _e("Numerasi: domain Geometri", "Kemampuan siswa menggunakan konsep geometri dan pengukuran dalam masalah sehari-hari.", "konteks", False, "konteks"),
    "num_bil": _e("Numerasi: domain Bilangan", "Kemampuan siswa menggunakan konsep dan operasi bilangan dalam masalah sehari-hari.", "konteks", False, "konteks"),
    "num_dat": _e("Numerasi: domain Data & Ketidakpastian", "Kemampuan siswa memahami data, grafik, dan peluang dalam masalah sehari-hari.", "konteks", False, "konteks"),
    "num_l1": _e("Numerasi: level Mengetahui (L1)", "Kemampuan siswa memahami fakta, proses, konsep, dan prosedur matematika.", "konteks", False, "konteks"),
    "num_l2": _e("Numerasi: level Menerapkan (L2)", "Kemampuan siswa menerapkan pengetahuan matematika pada konteks situasi nyata.", "konteks", False, "konteks"),
    "num_l3": _e("Numerasi: level Menalar (L3)", "Kemampuan siswa menganalisis data, menyimpulkan, dan memecahkan situasi baru yang kompleks.", "konteks", False, "konteks"),
    "lit_inf": _e("Literasi: membaca teks informasi", "Kemampuan siswa memahami, menggunakan, merefleksi, dan mengevaluasi teks non-fiksi.", "konteks", False, "konteks"),
    "lit_sas": _e("Literasi: membaca teks sastra", "Kemampuan siswa memahami, menggunakan, merefleksi, dan mengevaluasi teks fiksi/sastra.", "konteks", False, "konteks"),
    "lit_l1": _e("Literasi: menemukan isi teks (L1)", "Kemampuan siswa mengakses, menemukan, dan mengidentifikasi informasi eksplisit dalam teks.", "konteks", False, "konteks"),
    "lit_l2": _e("Literasi: memahami & menginterpretasi teks (L2)", "Kemampuan siswa membandingkan, menyimpulkan, dan menggabungkan ide dalam teks.", "konteks", False, "konteks"),
    "lit_l3": _e("Literasi: mengevaluasi & merefleksi teks (L3)", "Kemampuan siswa menganalisis, memprediksi, dan menilai konten serta bahasa dalam teks.", "konteks", False, "konteks"),

    # ---- Domain A: identitas & wilayah (konteks, tidak diubah sekolah) ----
    "jenis_sek": _e("Jenis sekolah (SMA, SMK, MA, dst.)", "Identitas satuan pendidikan.", "konteks", False, "konteks"),
    "sts_sek": _e("Status sekolah (negeri atau swasta)", "Status pengelolaan sekolah.", "konteks", False, "konteks"),
    "kurikulum": _e("Kurikulum yang dipakai", "Kurikulum Merdeka atau Kurikulum 2013.", "konteks", False, "konteks"),
    "daerah_khusus": _e("Berada di daerah khusus", "Sekolah berada di wilayah dengan kondisi geografis khusus (Kepmendikbudristek 160/P/2021).", "konteks", False, "konteks"),
    "kd_kokab": _e("Kabupaten/kota lokasi sekolah", "Wilayah kabupaten/kota tempat sekolah berada.", "konteks", False, "konteks"),
    "wilayah_bagian": _e("Wilayah waktu (Barat/Tengah/Timur)", "Pembagian wilayah menurut zona waktu Indonesia.", "konteks", False, "konteks"),
    "jenis_wilayah": _e("Berada di kabupaten atau kota", "Bentuk wilayah tempat sekolah berada.", "konteks", False, "konteks"),
    "status_wilayah": _e("Daerah perkotaan atau perdesaan", "Kondisi wilayah sekolah: urban atau rural.", "konteks", False, "konteks"),
    "pendidikan_sederajat": _e("Jenjang pendidikan sekolah", "SD/MI, SMP/MTs, atau SMA/SMK/MA.", "konteks", False, "konteks"),

    # ---- Domain B: sumber daya sekolah ----
    "proporsi_pendidik_min_s1": _e("Persentase guru berpendidikan minimal S1", "Porsi guru yang lulusan S1 ke atas dari seluruh guru.", "guru"),
    "proporsi_pendidik_sertifikasi": _e("Persentase guru bersertifikat pendidik", "Porsi guru yang sudah bersertifikasi dari seluruh guru.", "guru"),
    "jumlah_peserta_didik": _e("Jumlah siswa", "Total siswa di sekolah.", "konteks", False, "konteks"),
    "jumlah_pendidik": _e("Jumlah guru", "Total guru di sekolah.", "konteks", False, "konteks"),
    "rasio_pendidik_peserta_didik": _e("Perbandingan jumlah guru dengan siswa", "Seberapa banyak guru dibanding siswa.", "konteks", False, "konteks"),
    "jumlah_r_kelas": _e("Jumlah ruang kelas", "Banyaknya ruang kelas di sekolah.", "konteks", False, "konteks"),
    "ketersediaan_internet": _e("Internet di sekolah", "Apakah sekolah memiliki sambungan internet.", "sarpras"),
    "ketersediaan_listrik": _e("Listrik di sekolah", "Apakah sekolah memiliki listrik.", "sarpras"),
    "jumlah_komp_milik": _e("Jumlah komputer milik sekolah", "Banyaknya komputer yang dimiliki sekolah.", "sarpras"),
    "jumlah_perpus": _e("Jumlah perpustakaan", "Banyaknya perpustakaan di sekolah.", "sarpras"),
    "jumlah_rombel": _e("Jumlah kelas (rombongan belajar)", "Banyaknya kelas atau rombongan belajar.", "konteks", False, "konteks"),
    "jumlah_siswa_rombel": _e("Jumlah siswa per kelas", "Banyaknya siswa dalam satu kelas sasaran Asesmen Nasional (kelas V, VIII, atau XI).", "konteks", False, "konteks"),
    "jumlah_siswa_penerima_pip": _e("Jumlah siswa penerima PIP", "Banyaknya siswa penerima Program Indonesia Pintar.", "konteks", False, "konteks"),
    "rasio_siswa_penerima_pip": _e("Persentase siswa penerima PIP", "Porsi siswa penerima PIP dari seluruh siswa.", "konteks", False, "konteks"),
    "pip_recalc": _e("Persentase penerima PIP (hitung ulang)", "Tidak ada di kamus data; diduga hasil hitung ulang porsi penerima PIP.", "konteks", False, "konteks"),

    # ---- Domain C: latar belakang siswa (survei, diringkas per sekolah) ----
    "bg1": _e("Jenis kelamin siswa (yang terbanyak)", "Jenis kelamin mayoritas responden di sekolah.", "konteks", False, "konteks"),
    "bg2": _e("Jumlah keluarga yang tinggal serumah", "Berapa keluarga yang tinggal bersama di rumah siswa.", "konteks", False, "konteks"),
    "bg3": _e("Pendidikan tertinggi ayah", "Jenjang sekolah tertinggi yang diselesaikan ayah.", "sosek", False, "konteks"),
    "bg4": _e("Pendidikan tertinggi ibu", "Jenjang sekolah tertinggi yang diselesaikan ibu.", "sosek", False, "konteks"),
    "bg5": _e("Pekerjaan ayah", "Jenis pekerjaan ayah.", "sosek", False, "konteks"),
    "bg6": _e("Pekerjaan ibu", "Jenis pekerjaan ibu.", "sosek", False, "konteks"),
    "bg7": _e("Meja belajar di rumah", "Apakah siswa punya meja belajar di rumah.", "sosek", True, "naik"),
    "bg8": _e("Kamar tidur sendiri", "Apakah siswa punya kamar tidur sendiri.", "sosek", True, "naik"),
    "bg9": _e("Tempat belajar yang tenang di rumah", "Apakah ada tempat belajar yang tenang di rumah.", "sosek", True, "naik"),
    "bg10": _e("Listrik dan lampu untuk belajar malam hari", "Apakah ada penerangan memadai untuk belajar malam hari.", "sosek", True, "naik"),
    "bg11": _e("Komputer/laptop/tablet untuk belajar", "Apakah siswa punya perangkat untuk belajar di rumah.", "sosek", True, "naik"),
    "bg12": _e("Perangkat lunak pendidikan di rumah", "Apakah siswa punya perangkat lunak/program belajar.", "sosek", True, "naik"),
    "bg13": _e("Internet di rumah", "Apakah ada sambungan internet di rumah siswa.", "sosek", True, "naik"),
    "bg14": _e("Alat baca buku digital", "Apakah siswa punya alat baca buku digital (Kindle dsb.).", "sosek", True, "naik"),
    "bg15": _e("Buku fiksi/sastra di rumah", "Jumlah novel, kumpulan cerpen, atau puisi di rumah.", "sosek", True, "naik"),
    "bg16": _e("Buku sains/teknologi di rumah", "Jumlah buku sains atau teknologi di rumah.", "sosek", True, "naik"),
    "bg17": _e("Buku seni/musik/desain di rumah", "Jumlah buku seni, musik, atau desain di rumah.", "sosek", True, "naik"),
    "bg18": _e("Buku bahasa dan kamus di rumah", "Jumlah buku bahasa termasuk kamus di rumah.", "sosek", True, "naik"),
    "bg19": _e("Buku penunjang tugas sekolah di rumah", "Jumlah buku yang membantu mengerjakan tugas sekolah.", "sosek", True, "naik"),
    "bg20": _e("Televisi layar datar di rumah", "Jumlah televisi layar datar.", "sosek", False, "konteks"),
    "bg21": _e("Mobil di rumah", "Jumlah mobil yang dimiliki keluarga.", "sosek", False, "konteks"),
    "bg22": _e("Pendingin ruangan (AC) di rumah", "Jumlah AC di rumah.", "sosek", False, "konteks"),
    "bg23": _e("Ponsel pintar di rumah", "Jumlah ponsel dengan akses internet.", "sosek", False, "konteks"),
    "bg24": _e("Komputer tablet di rumah", "Jumlah tablet (Tab/iPad).", "sosek", False, "konteks"),
    "bg25": _e("Karya seni di rumah", "Jumlah lukisan atau patung seni.", "sosek", False, "konteks"),

    # ---- Domain D: indikator iklim & survei (0-100) ----
    "ses_siswa": _e("Tingkat sosial-ekonomi keluarga siswa", "Indeks status sosial-ekonomi siswa dari Asesmen Nasional.", "sosek", False, "konteks"),
    "ses_sekolah": _e("Tingkat sosial-ekonomi sekolah", "Indeks sosial-ekonomi sekolah (gabungan IASP dan Asesmen Nasional).", "sosek", False, "konteks"),
    "iasp": _e("Indeks akses sekolah", "Indeks Akses Satuan Pendidikan dari data SUSENAS.", "konteks", False, "konteks"),
    "pot": _e("Keterlibatan orang tua", "Seberapa aktif orang tua terlibat dalam pendidikan anak.", "sosek"),
    # keamanan
    "saf": _e("Rasa aman siswa di sekolah", "Seberapa aman siswa merasa saat berada di sekolah.", "iklim_aman"),
    "wel": _e("Rasa nyaman siswa di sekolah", "Seberapa nyaman siswa merasa di sekolah.", "iklim_aman"),
    "bul": _e("Keamanan siswa dari perundungan", "Seberapa aman siswa dari perundungan (bullying). Makin tinggi, makin sedikit perundungan.", "iklim_aman", True, "naik"),
    "sbu": _e("Keyakinan siswa mampu menghadapi perundungan", "Seberapa yakin siswa dapat menghadapi atau melaporkan perundungan.", "iklim_aman"),
    "pbu": _e("Program sekolah mencegah perundungan", "Kelengkapan program dan kebijakan sekolah tentang perundungan.", "iklim_aman"),
    "psa": _e("Program sekolah mencegah rokok, miras, dan narkoba", "Kelengkapan program dan kebijakan sekolah tentang penyalahgunaan zat.", "iklim_aman"),
    "esa": _e("Keamanan sekolah dari penyalahgunaan zat", "Seberapa bebas sekolah dari penyalahgunaan narkoba, rokok, dan zat adiktif. Makin tinggi, makin aman.", "iklim_aman", True, "naik"),
    "ecp": _e("Keamanan siswa dari hukuman fisik", "Seberapa aman siswa dari hukuman fisik. Makin tinggi, makin sedikit praktik hukuman fisik.", "iklim_aman", True, "naik"),
    "bcp": _e("Penolakan terhadap hukuman fisik", "Sikap warga sekolah terhadap hukuman fisik. Makin tinggi, makin kuat penolakan dan dukungan pada disiplin positif.", "iklim_aman", True, "naik"),
    "pcp": _e("Program sekolah mencegah hukuman fisik", "Kelengkapan program dan kebijakan sekolah tentang hukuman fisik.", "iklim_aman"),
    "esv": _e("Keamanan siswa dari kekerasan seksual", "Seberapa aman siswa dari kekerasan seksual. Makin tinggi, makin aman.", "iklim_aman", True, "naik"),
    "psv": _e("Program sekolah mencegah kekerasan seksual", "Kelengkapan program dan kebijakan sekolah tentang kekerasan seksual.", "iklim_aman"),
    # pembelajaran
    "plit": _e("Kualitas pembelajaran literasi", "Seberapa baik pembelajaran literasi berjalan di kelas.", "pembelajaran"),
    "pnum": _e("Kualitas pembelajaran numerasi", "Seberapa baik pembelajaran numerasi berjalan di kelas.", "pembelajaran"),
    "ain": _e("Pembelajaran disesuaikan dengan kemampuan siswa", "Seberapa jauh guru menyesuaikan pengajaran dengan kemampuan tiap siswa.", "pembelajaran"),
    "caf": _e("Umpan balik membangun dari guru", "Seberapa sering guru memberi umpan balik yang membantu siswa memperbaiki diri.", "guru"),
    "enp": _e("Penerapan praktik pembelajaran inovatif", "Seberapa sering guru menerapkan cara mengajar yang baru.", "pembelajaran"),
    "occ": _e("Suasana kelas yang mendukung belajar", "Seberapa kondusif suasana kelas untuk belajar.", "pembelajaran"),
    "pbr": _e("Penghargaan dan sanksi yang adil", "Seberapa proporsional penghargaan dan sanksi di kelas.", "pembelajaran"),
    "pmu": _e("Keterlibatan siswa dalam belajar", "Seberapa aktif siswa berpartisipasi dalam kegiatan belajar.", "pembelajaran"),
    "tsc": _e("Kegiatan belajar yang interaktif", "Seberapa sering kegiatan belajar melibatkan interaksi aktif.", "pembelajaran"),
    "ach": _e("Harapan akademik dari guru", "Seberapa tinggi harapan guru terhadap capaian siswa, menurut siswa.", "pembelajaran"),
    # guru
    "akc": _e("Bimbingan guru dalam belajar", "Seberapa jelas guru membimbing siswa dalam belajar, menurut siswa.", "guru"),
    "tas": _e("Perhatian dan kepedulian guru", "Seberapa peduli guru kepada siswa, menurut siswa.", "guru"),
    # inklusi & toleransi
    "dib": _e("Perilaku terhadap siswa penyandang disabilitas", "Bagaimana warga sekolah bersikap kepada siswa disabilitas.", "inklusi"),
    "dic": _e("Pendapat tentang siswa penyandang disabilitas", "Pandangan warga sekolah tentang siswa disabilitas.", "inklusi"),
    "die": _e("Perasaan terhadap siswa penyandang disabilitas", "Perasaan warga sekolah terhadap siswa disabilitas.", "inklusi"),
    "eqc": _e("Dukungan sekolah pada kesetaraan budaya", "Dukungan pimpinan dan guru terhadap kesetaraan budaya.", "inklusi"),
    "eqr": _e("Dukungan sekolah pada kesetaraan agama", "Dukungan pimpinan dan guru terhadap kesetaraan agama.", "inklusi"),
    "isb": _e("Sikap tidak membeda-bedakan dalam pembelajaran (siswa)", "Penilaian siswa soal sikap non-diskriminasi di kelas.", "inklusi"),
    "itb": _e("Sikap tidak membeda-bedakan dalam pembelajaran (guru)", "Penilaian guru soal sikap non-diskriminasi di kelas.", "inklusi"),
    "kkg": _e("Pemahaman siswa tentang kesetaraan gender", "Pemahaman siswa tentang kesetaraan gender.", "inklusi"),
    "pkg": _e("Perilaku siswa terhadap kesetaraan gender", "Perilaku siswa terkait kesetaraan gender.", "inklusi"),
    "skg": _e("Sikap siswa terhadap kesetaraan gender", "Sikap siswa terhadap kesetaraan gender.", "inklusi"),
    "rkg": _e("Kebijakan sekolah mendukung kesetaraan gender", "Kelengkapan kebijakan sekolah tentang kesetaraan gender.", "inklusi"),
    "rpi": _e("Program sekolah mencegah intoleransi", "Kelengkapan program sekolah untuk mencegah intoleransi.", "inklusi"),
    "toc": _e("Toleransi budaya pimpinan dan guru", "Tingkat toleransi budaya di kalangan pimpinan dan guru.", "inklusi"),
    "tor": _e("Toleransi agama pimpinan dan guru", "Tingkat toleransi agama di kalangan pimpinan dan guru.", "inklusi"),
    # kesiapsiagaan & karakter (tidak ada bukti di paper yang dikaji)
    "spab_1": _e("Pemahaman risiko bencana", "Pemahaman dan sikap terhadap risiko bencana.", "konteks", False, "konteks"),
    "spab_2": _e("Manajemen penanggulangan bencana sekolah", "Kesiapan sekolah mengelola bencana dan menjaga kesinambungan belajar.", "konteks", True, "naik"),
    "spab_3": _e("Sarana keselamatan bencana", "Ketersediaan sarana dan prasarana keselamatan bencana.", "konteks", True, "naik"),
    "aakn": _e("Keterhubungan dengan alam", "Perasaan siswa bahwa diri adalah bagian dari alam dan peduli saat melihat kerusakan alam.", "konteks", False, "konteks"),
    "aamn": _e("Minat pelestarian alam", "Ketertarikan siswa mempelajari isu lingkungan alam dan cara pelestariannya.", "konteks", False, "konteks"),
    "aapr": _e("Partisipasi pelestarian alam", "Keterlibatan siswa dalam aktivitas menjaga lingkungan seperti hemat energi dan daur ulang.", "konteks", False, "konteks"),
    "abkr": _e("Kontribusi isu komunitas sekolah", "Keterlibatan siswa menyelesaikan masalah sosial, keadilan, dan kebersamaan di sekolah.", "konteks", False, "konteks"),
    "abmk": _e("Kepedulian pada komunitas sekolah", "Minat siswa menjalankan kehidupan sekolah yang demokratis, adil, dan sejahtera.", "konteks", False, "konteks"),
    "amka": _e("Sikap siswa pada kesetaraan agama", "Dukungan siswa atas kesetaraan hak antara kelompok agama mayoritas dan minoritas.", "konteks", False, "konteks"),
    "amkb": _e("Sikap siswa pada kesetaraan budaya", "Dukungan siswa atas kesetaraan hak antara kelompok budaya mayoritas dan minoritas.", "konteks", False, "konteks"),
    "amkg": _e("Sikap siswa pada kesetaraan gender", "Dukungan siswa atas kesetaraan hak dan peran laki-laki dan perempuan.", "konteks", False, "konteks"),
    "amta": _e("Toleransi agama siswa", "Penerimaan dan penghargaan siswa terhadap keragaman agama.", "konteks", False, "konteks"),
    "amtb": _e("Toleransi budaya siswa", "Penerimaan dan penghargaan siswa terhadap keragaman budaya.", "konteks", False, "konteks"),
    "grkp": _e("Kepedulian isu sosial & lingkungan", "Kepedulian siswa terhadap penyelesaian masalah sosial dan lingkungan sekitar.", "konteks", False, "konteks"),
    "grpb": _e("Berbagi fasilitas bersama", "Sikap siswa rela berbagi dan menjaga fasilitas umum bersama.", "konteks", False, "konteks"),
    "grpr": _e("Partisipasi aktivitas sosial", "Peran aktif siswa dalam kegiatan bersama memperbaiki lingkungan sosial dan fisik.", "konteks", False, "konteks"),
    "kgki": _e("Kepedulian isu global", "Kesadaran siswa berkontribusi pada permasalahan yang berdampak luas secara global.", "konteks", False, "konteks"),
    "kgmb": _e("Minat pada budaya dunia", "Ketertarikan siswa mempelajari keragaman budaya, tradisi, dan gaya hidup berbagai negara.", "konteks", False, "konteks"),
    "kmpe": _e("Pengelolaan emosi & pengendalian diri", "Kemampuan siswa mengelola emosi dan motivasi untuk menuntaskan tugas dengan baik.", "konteks", False, "konteks"),
    "kmpr": _e("Perencanaan reflektif", "Kemampuan siswa menyusun strategi belajar berdasarkan penilaian atas kemampuan dirinya.", "konteks", False, "konteks"),
    "krbb": _e("Senang berpikir berbeda", "Kebiasaan siswa memikirkan cara-cara baru dan kreatif untuk melakukan sesuatu.", "konteks", False, "konteks"),
    "krmi": _e("Menerapkan ide baru", "Kemampuan siswa memakai cara baru untuk memecahkan masalah sehari-hari.", "konteks", False, "konteks"),
    "krmk": _e("Membuat karya baru", "Kemampuan siswa menghasilkan karya kreatif di bidang sains, seni, teknologi, atau literatur.", "konteks", False, "konteks"),
    "nkae": _e("Analisis & evaluasi informasi", "Kemampuan siswa membandingkan dan menilai kebenaran serta risiko informasi dari berbagai sudut pandang.", "konteks", False, "konteks"),
    "nkpi": _e("Penelusuran informasi", "Kemampuan siswa mencari informasi dan jawaban dari berbagai sumber secara kritis.", "konteks", False, "konteks"),
    "nkre": _e("Refleksi etis dalam mengambil keputusan", "Kemampuan siswa mempertimbangkan etika saat mengambil keputusan.", "konteks", False, "konteks"),
}


# --------------------------------------------------------------------------------------
# Fungsi bantu. Nama kolom di model (diverifikasi dari prep_*.pkl):
#   skor_lag   : num_lag1, lit_lag1
#   biasa      : saf__lag1, jumlah_komp_milik__lag1, ...
#   rata survei: bg7_m__lag1  (rata-rata jawaban siswa per sekolah)
#   opsi kerja : bg5_J__lag1, bg6_B__lag1  (porsi siswa yang orang tuanya berpekerjaan pilihan itu)
# --------------------------------------------------------------------------------------
_RATA = re.compile(r"^(bg\d+)_m$")
_OPSI = re.compile(r"^(bg[56])_([a-n])$")


def _dasar(feature: str) -> str:
    f = feature.strip().lower()
    if f in ("num_lag1", "lit_lag1"):
        return f[: -len("_lag1")]
    return f[: -len("__lag1")] if f.endswith("__lag1") else f


def kunci(feature: str) -> str:
    """`saf__lag1` -> `saf`; `bg7_m__lag1` -> `bg7`; `bg5_J__lag1` -> `bg5_j`; `num_lag1` -> `num`."""
    d = _dasar(feature)
    m = _RATA.match(d)
    return m.group(1) if m else d


def _opsi(feature: str):
    return _OPSI.match(_dasar(feature))


def info(feature: str) -> dict | None:
    m = _opsi(feature)
    if m:
        bg, o = m.group(1), m.group(2)
        orang = "ayah" if bg == "bg5" else "ibu"
        return dict(label=f"Porsi siswa dengan {orang} berpekerjaan: {PEKERJAAN[o]}",
                    arti=f"Persentase siswa di sekolah yang {orang}nya {PEKERJAAN[o]}.",
                    tema="sosek", ubah=False, arah="konteks")
    return K.get(kunci(feature))


def _rata_survei(feature: str) -> bool:
    return bool(_RATA.match(_dasar(feature)))


def label(feature: str) -> str:
    e = info(feature)
    if not e:
        return f"Indikator {kunci(feature).upper()} (belum ada terjemahan)"
    return e["label"] + (" (rata-rata sekolah)" if _rata_survei(feature) else "")


def angka_bermakna(feature: str) -> bool:
    """Skala rata-rata survei bg*_m dan porsi pekerjaan tidak dijelaskan di kamus data,
    jadi angkanya tidak ditampilkan ke awam; cukup posisinya terhadap nilai tengah."""
    return not (_rata_survei(feature) or _opsi(feature) or kunci(feature) == "kd_kokab")


def arti_nilai(feature: str, nilai) -> str | None:
    """Teks nilai untuk awam. None bila tidak ada nilai atau angkanya tidak bermakna bagi awam."""
    if nilai is None or nilai == "" or not angka_bermakna(feature):
        return None
    if isinstance(nilai, str):
        s = nilai.strip()
        return s.upper() if kunci(feature) == "jenis_sek" else s.capitalize()
    try:
        v = float(nilai)
    except (TypeError, ValueError):
        return str(nilai)
    return f"{v:.1f}".replace(".", ",") if abs(v) < 1000 else f"{v:,.0f}".replace(",", ".")


def posisi(nilai, tengah) -> str | None:
    """'di bawah' / 'di atas' / 'sekitar' nilai tengah sekolah lain; None bila tidak bisa dibandingkan."""
    try:
        v, m = float(nilai), float(tengah)
    except (TypeError, ValueError):
        return None
    batas = max(abs(m) * 0.03, 1e-6)
    return "sekitar" if abs(v - m) <= batas else ("di atas" if v > m else "di bawah")
