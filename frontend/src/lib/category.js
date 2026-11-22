/* Satu fungsi dipakai semua halaman untuk label + warna kategori skor (Category enum di openapi).
   Ambang skor sama seperti fungsi cat() pada mockup prototipe.html. */
const META = {
  sangat_baik: { label: 'Sangat Baik', cls: 'ok' },
  baik: { label: 'Baik', cls: 'ok' },
  sedang: { label: 'Sedang', cls: 'md' },
  kurang: { label: 'Kurang', cls: 'or' },
  perlu_perhatian: { label: 'Perlu Perhatian', cls: 'hi' },
};

export function categoryFromScore(score) {
  if (score >= 85) return 'sangat_baik';
  if (score >= 70) return 'baik';
  if (score >= 55) return 'sedang';
  if (score >= 40) return 'kurang';
  return 'perlu_perhatian';
}

/* Terima kategori (string enum) atau skor (number) langsung. */
export function categoryMeta(value) {
  const key = typeof value === 'number' ? categoryFromScore(value) : value;
  return META[key] || META.perlu_perhatian;
}

export const TARGET_LABEL = { lit: 'Literasi', num: 'Numerasi' };
