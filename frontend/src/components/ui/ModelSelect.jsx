/* Dropdown pilihan model forecast. Urutan tetap (lihat doc §2.1), dan TIDAK menampilkan nilai evaluasi. */
export const MODEL_ORDER = ['E_sel', 'E_gabungan', 'D_sosek_agregat_iklim_akreditasi', 'C_sosek_siswa', 'B_sumberdaya_sekolah', 'A_identitas_wilayah'];

export function sortModels(models) {
  return [...models].sort((a, b) => MODEL_ORDER.indexOf(a.name) - MODEL_ORDER.indexOf(b.name));
}

export default function ModelSelect({ models, value, onChange, id = 'model' }) {
  return (
    <select id={id} value={value ?? ''} onChange={e => onChange(Number(e.target.value))}>
      {sortModels(models).map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
    </select>
  );
}
