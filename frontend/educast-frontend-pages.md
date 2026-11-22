# EduCast: Spesifikasi Per Halaman untuk Implementasi Frontend

Dokumen ini pelengkap `educast-openapi.yaml`. Setiap halaman berisi: route, peran, endpoint yang dipanggil, state, komponen, aksi, dan kasus tepi. Referensi visual: prototipe `educast.html` (nama route dan layout sama).

## 0. Aturan Global

**Stack acuan:** SPA dengan hash routing (`#/s-beranda`, `#/k-cari`, dst). Bahasa UI: Indonesia.

**Auth**
- Token disimpan di memori + `sessionStorage`; kirim `Authorization: Bearer <token>`.
- Saat app dibuka: bila ada token, panggil `GET /auth/me`. 401 berarti hapus token lalu ke `#/login`.
- Route guard: prefix `s-` hanya untuk `role=sekolah`, `k-` hanya untuk `role=kemendikbud`. Salah peran: redirect ke beranda peran sendiri. Respons 403 diperlakukan sama.
- Interceptor global: 401 ke login (simpan route tujuan); 403 ke beranda peran; 5xx tampilkan toast "Terjadi kesalahan, coba lagi".

**Shell (setelah login)**
- Sidebar navy datar. Menu sekolah: Beranda, Data Sekolah, Tentang Model. Menu Kemendikbud: Beranda, Cari Sekolah, Forecast, Analisis & Prediksi, Peta Wilayah, Rekomendasi, Data & Metodologi, Tentang Model, Tentang Aplikasi.
- Header: kiri "Halo, {user.name}"; kanan badge peran + avatar. Menu avatar berisi nama, email, "Profil" (hanya sekolah), "Keluar" (`POST /auth/logout`, hapus token, ke login). **Tidak ada breadcrumb.**
- Data header dari `GET /auth/me`.

**Konvensi tampilan**
- Skor: 1 desimal, pemisah desimal koma (`62,3`). Angka besar pakai titik (`436.897`).
- Kategori skor (`Category`) → label dan warna: `sangat_baik` "Sangat Baik" (≥85), `baik` "Baik" (≥70), `sedang` "Sedang" (≥55), `kurang` "Kurang" (≥40), `perlu_perhatian` "Perlu Perhatian". Satu fungsi `categoryMeta()` dipakai semua halaman.
- Target: `lit` = "Literasi", `num` = "Numerasi". Hanya dua target ini.
- Setiap data fetch punya 4 state: loading (skeleton), empty, error (pesan + tombol "Coba lagi"), sukses. Pesan error ambil dari `error.message` (sudah berbahasa Indonesia).
- Tanpa emoji, tanpa gradient, radius kecil, ikon SVG garis. Dukung mode terang dan gelap lewat CSS variables.
- Pagination: `page`, `per_page`, respons `meta.total_pages`.

**Komponen bersama** (buat sekali)
`KpiCard`, `CategoryBadge`, `TrendChart` (garis LIT dan NUM per tahun, titik prediksi putus-putus), `Gauge`, `ShapBars` (bar horizontal; positif satu warna, negatif warna lain; baris base value dan prediksi), `DataTable` (+ pagination), `Modal`, `Tabs`, `ModelSelect`, `EmptyState`, `ErrorState`, `Toast`.

---

## 1. Halaman Publik

### 1.1 Login: `#/login`
- **Endpoint:** `POST /auth/login`
- **UI:** pilihan peran (Sekolah / Kemendikbud) berupa segmented control, field email, kata sandi (tombol tampilkan), tombol "Masuk", tautan "Daftar".
- **Aksi:** kirim `{role, email, password}`. Sukses: simpan token, ke `#/s-beranda` atau `#/k-beranda`.
- **Error:** `invalid_credentials` dan `wrong_role` tampil sebagai pesan inline di atas tombol. Tombol nonaktif saat request berjalan.
- **Validasi klien:** email valid, kata sandi tidak kosong.

### 1.2 Register: `#/register`
- **Endpoint:** `POST /auth/register`
- **UI:** pilih peran. Field sekolah: nama sekolah, NPSN (tepat 8 digit), email, kata sandi, konfirmasi. Field Kemendikbud: nama, unit kerja (dropdown: Pusat Asesmen Pendidikan, Direktorat Jenderal PAUD Dikdasmen, Dinas Pendidikan Provinsi, Dinas Pendidikan Kabupaten/Kota, Lainnya), email, kata sandi, konfirmasi.
- **Validasi klien:** NPSN `^\d{8}$`; kata sandi minimal 8 karakter; konfirmasi sama. Validasi server tetap dipakai (`409 email_taken`, `422`) dan ditampilkan di bawah field `details.field`.
- **Sukses:** toast "Akun dibuat", ke `#/login` dengan email terisi dan peran yang sama.

---

## 2. Peran Sekolah (`s-*`)

### 2.1 Beranda Sekolah: `#/s-beranda`
- **Endpoint:** `GET /schools/me/dashboard` (saat masuk), `GET /models` (isi dropdown), `POST /schools/me/forecasts` (tombol), `GET /forecasts/{run_id}/results/{id}/shap` dan `/recommendations` (tab).
- **Susunan dari atas ke bawah:**
  1. Baris KPI: jumlah siswa, rentang tahun, rata-rata LIT tahun terakhir, rata-rata NUM tahun terakhir (`student_count`, `first_year`..`last_year`, `last_lit`, `last_num`).
  2. **Kartu pengaturan forecast** (di atas grafik): `ModelSelect` (6 pilihan, urutan: E_sel, E_gabungan, D_sosek_agregat_iklim_akreditasi, C_sosek_siswa, B_sumberdaya_sekolah, A_identitas_wilayah) dan tombol "Forecast tahun {last_year+1}". **Dropdown tidak menampilkan nilai evaluasi.**
  3. Kartu grafik "Tren Literasi dan Numerasi per tahun" (`years[]`). Bila ada forecast, tambahkan titik prediksi tahun target.
  4. **Hasil forecast** (di bawah grafik): tab "Hasil forecast", "SHAP", "Rekomendasi".
- **Tab Hasil forecast:** dua gauge (LIT dan NUM) dengan prediksi, selisih terhadap tahun terakhir (`delta`, tanda + atau -), `CategoryBadge`; banner "Fokus utama: {focus_target}".
- **Tab SHAP:** dua `ShapBars` (LIT dan NUM) dari `/shap`; tampilkan base value dan prediksi; keterangan singkat cara membaca (positif menaikkan, negatif menurunkan).
- **Tab Rekomendasi:** banner fokus + daftar kartu `{priority, title, description}`.
- **Aksi tombol Forecast:** `POST {model_id}`; selama berjalan tombol loading dan nonaktif. Sukses: simpan `run_id`, render hasil.
- **Kasus tepi**
  - `student_count = 0`: tampilkan EmptyState "Belum ada data" dengan tautan ke Data Sekolah; tombol Forecast nonaktif.
  - `warnings` memuat `short_history`: banner kuning "Data kurang dari 3 tahun, hasil kurang andal".
  - `forecast = null` atau `stale = true`: sembunyikan hasil lama, tampilkan catatan "Data atau pengaturan berubah, tekan Forecast".
  - Ganti model di dropdown tanpa menekan tombol: tandai hasil lama sebagai kedaluwarsa (jangan hitung otomatis).
  - `422 no_data`: toast dengan pesan server.

### 2.2 Data Sekolah: `#/s-data`
Satu-satunya halaman data (tidak ada menu unggah atau simulasi terpisah).
- **Endpoint:** `GET /meta/data-format`, `GET /schools/me/records/summary`, `GET /schools/me/records` (tabel), `GET /schools/me/records/{id}`, `GET /schools/me/records/domains/{domain}`, `POST /schools/me/uploads/validate`, `POST /schools/me/uploads/{id}/commit`, `DELETE /schools/me/uploads/{id}`, `GET /schools/me/uploads`, `DELETE /schools/me/records?confirm=true`.
- **Susunan:**
  1. **Ringkasan per tahun**: tabel `years[]` (tahun, jumlah siswa, rata LIT, rata NUM) + total siswa.
  2. **Panel Unggah data**:
     - Radio mode: "Tambah data" (`tambah`) atau "Ganti semua data" (`ganti`), dengan penjelasan singkat tiap mode (tambah: kd_siswa yang sudah ada ditolak dan tidak ditimpa; ganti: data lama dihapus semua).
     - Pilih berkas CSV **atau** tempel teks CSV. Pemisah koma atau titik koma dikenali server.
     - Tombol "Periksa data" memanggil `/uploads/validate`.
     - **Hasil pemeriksaan:** kartu `total_rows`, `valid_rows`, `rejected_rows`; tabel penolakan (`line`, `kd_siswa`, `reason`) dengan teks "menampilkan N dari {rejected_rows}" bila terpotong; mode `ganti` menampilkan "{existing_rows_replaced} baris lama akan dihapus".
     - Tombol "Tambahkan {valid_rows} baris" atau "Ganti semua data" (dengan konfirmasi modal untuk `ganti`) memanggil `/commit`; tombol "Batal" memanggil `DELETE /uploads/{id}`. Nonaktif bila `valid_rows = 0`.
     - Setelah commit sukses: refresh ringkasan, tabel, kartu kategori, riwayat; toast dengan `rows_added` dan `rows_rejected`.
     - Error 422 tingkat berkas (`missing_required_columns`, `unknown_columns`, `empty_file`): tampil sebagai banner merah di panel, tanpa hasil pemeriksaan. `410` (kedaluwarsa): pesan "Hasil pemeriksaan kedaluwarsa, periksa ulang". `409 data_changed`: sama, minta periksa ulang.
  3. **Tabel data per siswa:** kolom `kd_siswa, tahun, jenis_sek, sts_sek, lit, num`; input cari (debounce 300 ms, param `q`), filter tahun (opsi dari ringkasan), pagination 20 per halaman. Klik baris membuka **popup Detail siswa** (`/records/{id}`), isinya dikelompokkan per kategori (Wajib, A, B, C, D, Lain); kolom kosong disembunyikan atau diberi tanda "-".
  4. **Enam kartu kategori** (Wajib, A, B, C, D, Lain) dari `/meta/data-format.domains`: judul, jumlah kolom, daftar nama kolom, tombol "Detail" yang membuka popup tabel `GET /records/domains/{key}` (kolom dari `columns`, pagination). Kolom opsional (EXTRA_AN, subskor) muncul hanya bila ada isinya.
  5. **Riwayat** (tombol membuka popup): tabel `UploadLog` (waktu, sumber, mode: Tambah/Ganti/Hapus, baris ditambah, baris ditolak).
  6. **Hapus semua data**: tombol merah; modal konfirmasi dengan mengetik "HAPUS"; memanggil DELETE dengan `confirm=true`; sukses: kosongkan semua tampilan dan catat riwayat.
- **Empty state:** tanpa data, ringkasan dan tabel menampilkan "Belum ada data. Unggah berkas CSV di atas."
- **Catatan:** file hanya diproses setelah "Periksa data"; jangan unggah otomatis saat file dipilih.

### 2.3 Profil: `#/s-profil`
- **Endpoint:** `GET /schools/me` (atau dari `/auth/me`).
- **UI:** kartu baca-saja: nama sekolah, NPSN, jenjang, status, provinsi, wilayah, email akun. Tidak ada form ubah (belum ada endpoint). Tautan ke Data Sekolah.
- Diakses dari menu avatar (tidak ada di sidebar).

### 2.4 Tentang Model (sekolah): `#/s-model`
- **Endpoint:** `GET /models`.
- **UI:** penjelasan model (FT-Transformer, tren per tahun, SHAP) berupa teks statis, lalu **tabel validasi**: kolom Model | SMAPE | MAE | RMSE untuk Gabungan, dan juga untuk NUM (dan LIT bila `metrics.lit` ada). Nilai terkecil per kolom ditebalkan. Format `7,04` dan `4,169`.
- Halaman yang sama dipakai Kemendikbud (komponen `ModelPage` bersama, lihat 3.8).

---

## 3. Peran Kemendikbud (`k-*`)

### 3.1 Beranda: `#/k-beranda`
- **Endpoint:** `GET /analytics/overview?target=...&year=...`, `GET /analytics/provinces?target=...&limit=5`.
- **UI:** toggle target (Literasi / Numerasi); empat KPI: Total Sekolah, Stabil atau Meningkat (%), Berisiko Menurun (%), Perlu Perhatian Khusus (%); ringkas peringkat provinsi (tautan ke Analisis); tautan pintas ke Peta dan Cari Sekolah.
- Ganti toggle memanggil ulang dua endpoint. Angka dari server, jangan hitung di klien.

### 3.2 Cari Sekolah: `#/k-cari`
- **Endpoint:** `GET /schools?q=`, `GET /schools/{id}`, `GET /schools/{id}/history`, `GET /forecasts/{run_id}/results/{id}/shap`, `/recommendations`.
- **UI daftar:** input cari (nama, NPSN, provinsi; debounce 300 ms; minimal 2 karakter), filter provinsi dan jenjang, hasil dalam daftar kartu (nama, NPSN, wilayah, skor prediksi + `CategoryBadge`), pagination.
- **Detail sekolah** (klik kartu, layar atau panel detail dengan tombol kembali) berupa tab:
  - **Ringkasan:** identitas dan skor prediksi LIT dan NUM terbaru.
  - **Detail Prediksi:** gauge dan angka; **kartu "Penjelasan SHAP"** (`ShapBars` untuk LIT dan NUM, plus teks cara membaca). **Tidak ada** tombol "Tahun prediksi 2026" dan **tidak ada** tombol "Bandingkan tahun".
  - **Tren Historis:** `TrendChart` dari `history`.
  - **Faktor Dominan:** daftar fitur teratas dari SHAP (nama fitur, arah, nilai).
  - **Rekomendasi:** dari `/recommendations`.
- **Kasus tepi:** `latest_forecast = null` berarti tab Detail Prediksi, Faktor Dominan, Rekomendasi menampilkan EmptyState "Belum ada forecast untuk sekolah ini" dengan tautan ke halaman Forecast (sekolah terpilih otomatis). Hasil kosong pencarian: "Tidak ada sekolah cocok".

### 3.3 Forecast: `#/k-forecast`
- **Endpoint:** `GET /models`, `GET /schools?q=` (pemilih sekolah), `GET /forecasts/preview-trend`, `POST /forecasts`, `GET /forecasts/{id}`, `/forecasts/{id}/summary`, `/results/{rid}/shap`, `/recommendations`.
- **Susunan (sama dengan Beranda Sekolah):** kartu pengaturan di atas grafik, grafik, lalu hasil.
  1. **Kartu pengaturan:** segmented "Satu Indonesia" (`national`) atau "Pilih sekolah" (`schools`); `ModelSelect`; bila `schools`: pemilih sekolah multi-pilih dengan pencarian dan chip yang bisa dihapus (minimal 1); tombol "Forecast".
  2. **Grafik tren:** dari `/forecasts/preview-trend`. `national` = rata-rata seluruh sekolah di database; `schools` = **satu garis per sekolah terpilih**, tidak dirata-ratakan.
  3. **Hasil:**
     - `national`: satu hasil seperti 2.1 (gauge, SHAP, rekomendasi), judul "Satu Indonesia (rata-rata N sekolah)".
     - `schools`: **tab per sekolah** (satu `ForecastResult` per sekolah), tiap tab berisi hasil lengkap seperti 2.1; di atasnya **kartu perbandingan** (`/summary`: jumlah naik, jumlah turun, sebaran kategori) dan **tabel "Prediksi per sekolah"** (sekolah, tahun terakhir, LIT terakhir, LIT prediksi, NUM terakhir, NUM prediksi, kategori, tren). Klik baris tabel berpindah ke tab sekolah tersebut.
- **Aksi:** setiap perubahan scope, model, atau sekolah mengubah grafik pratinjau dan menandai hasil lama kedaluwarsa ("Pengaturan berubah, tekan Forecast ulang"). Forecast baru hanya saat tombol ditekan.
- **Kasus tepi:** `schools` tanpa pilihan: tombol nonaktif; sekolah terpilih tanpa data: hasilnya hilang dari tab dengan catatan; batas wajar pilihan (misalnya 50 sekolah): tampilkan peringatan bila lebih.

### 3.4 Analisis & Prediksi: `#/k-analisis`
- **Endpoint:** `GET /analytics/distribution`, `GET /analytics/provinces`.
- **UI:** toggle target; kartu sebaran kategori (bar atau donat dari `buckets`, label + persen + jumlah); peringkat provinsi (tabel: peringkat, provinsi, skor, kategori, jumlah sekolah), urut dari skor terendah atau tertinggi (toggle).

### 3.5 Peta Wilayah: `#/k-peta`
- **Endpoint:** `GET /meta/provinces/geojson`, `GET /analytics/provinces`, `GET /analytics/provinces/{id}`.
- **UI:** peta geografis 34 provinsi (render dari GeoJSON, proyeksi sederhana, tidak perlu library peta), toggle target mewarnai provinsi berdasar `category` (legenda 5 kategori), hover tooltip (nama, skor), klik provinsi memilih dan memuat **panel Ringkasan wilayah** (jumlah sekolah, skor, kategori, `distribution`).
- Ambil GeoJSON sekali dan cache. Provinsi tanpa data diberi warna netral "Belum ada data".

### 3.6 Rekomendasi: `#/k-rekom`
- **Endpoint:** tidak ada (konten statis kebijakan, tiga tab). Bila nanti butuh dinamis, gunakan `/analytics/provinces` untuk menyorot provinsi berisiko. Simpan teks di satu berkas konten agar mudah diganti.

### 3.7 Data & Metodologi: `#/k-data`
- **Endpoint:** `GET /meta/data-format` (daftar kolom dan domain), selebihnya teks statis (sumber data, alur pra-pemrosesan, metodologi forecast).

### 3.8 Tentang Model: `#/k-model`
- Komponen yang sama dengan 2.4 (`GET /models`).

### 3.9 Tentang Aplikasi: `#/k-tentang`
- Teks statis (tujuan, peran pengguna, catatan versi). Tanpa endpoint.

---

## 4. Urutan Implementasi yang Disarankan

1. Shell, routing, auth (Login, Register, guard, interceptor).
2. Komponen bersama (`categoryMeta`, `TrendChart`, `Gauge`, `ShapBars`, `DataTable`, `Modal`).
3. Data Sekolah (alur unggah adalah bagian paling berisiko).
4. Beranda Sekolah (Forecast, SHAP, Rekomendasi) lalu gunakan ulang untuk Forecast Kemendikbud.
5. Cari Sekolah, Analisis, Peta, Beranda Kemendikbud.
6. Halaman statis dan Tentang Model.

## 5. Mock dan Pengujian

- Buat adapter API dengan mock berbasis contoh di `educast-openapi.yaml` agar frontend jalan sebelum backend siap; satu flag `USE_MOCK`.
- Akun demo untuk mock: sekolah `smanegeri1@sch.id` (NPSN `80808080`), Kemendikbud `admin@kemdikbud.go.id`, kata sandi `demo12345`.
- Uji minimal: guard peran; unggah mode `tambah` dengan `kd_siswa` ganda (ditolak) dan mode `ganti`; forecast `schools` menghasilkan hasil per sekolah (bukan rata-rata); SHAP `base_value + sum(items) = prediction`; ganti model mengosongkan hasil lama.

## 6. Keputusan Terbuka (jangan diasumsikan)

- Kunci unik siswa: saat ini `kd_siswa` saja (satu siswa satu tahun). Bila berubah ke `kd_siswa + tahun`, kode penolakan `kd_siswa_exists` dan teks bantuan di panel unggah ikut berubah.
- Metrik LIT di Tentang Model belum ada; tampilkan kolomnya hanya bila `metrics.lit` terisi.
- Prediksi dan SHAP di prototipe adalah simulasi; frontend cukup mengikuti kontrak API.
