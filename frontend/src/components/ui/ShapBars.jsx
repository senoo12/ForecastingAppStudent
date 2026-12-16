import { fmt, sign } from '../../lib/format.js';

/* explanation: {target, base_value, prediction, items:[{feature, value, label?, nilai?, pembanding?, kelompok?, dapat_diubah_sekolah?}]}.
   Tampilan untuk awam: nama faktor berbahasa Indonesia, nilai sekolah vs nilai tengah sekolah lain, dan pengaruhnya dalam "poin".
   Rumus teknis (base value + Σ SHAP = prediksi) disimpan dalam bagian lipat di bawah. */
export default function ShapBars({ explanation }) {
  const { base_value, prediction, items } = explanation;
  const sum = items.reduce((a, it) => a + it.value, 0);
  const maxAbs = Math.max(...items.map(it => Math.abs(it.value)), 1e-6);

  return (
    <div className="stack" style={{ gap: 10 }}>
      <p className="muted" style={{ fontSize: 13 }}>
        Batang hijau menaikkan prediksi, batang merah menurunkannya, dibandingkan sekolah dengan profil rata-rata. Satuannya poin skor.
      </p>
      <div>
        {items.map(it => {
          const pct = (Math.abs(it.value) / maxAbs) * 50;
          const positive = it.value >= 0;
          return (
            <div className="shap-row" key={it.feature} style={{ alignItems: 'flex-start' }}>
              <span className="feat" style={{ flex: '0 0 42%' }}>
                <b style={{ fontWeight: 600 }}>{it.label || it.feature}</b>
                <span className="muted" style={{ display: 'block', fontSize: 12 }}>
                  {it.nilai && it.pembanding && it.posisi ? `Sekolah ini ${it.nilai}, ${it.posisi} nilai tengah sekolah lain (${it.pembanding})`
                    : it.posisi ? `Sekolah ini ${it.posisi} nilai tengah sekolah lain`
                    : it.nilai ? `Sekolah ini: ${it.nilai}` : ''}
                  {it.dapat_diubah_sekolah === false ? `${it.nilai || it.posisi ? ' · ' : ''}konteks, tidak dapat diubah sekolah` : ''}
                </span>
              </span>
              <div className="shap-track" style={{ marginTop: 6 }}>
                <div className="bar" style={{
                  background: positive ? '#2bb673' : '#e5534b',
                  left: positive ? '50%' : `${50 - pct}%`,
                  width: `${pct}%`,
                }} />
              </div>
              <span className="val">{sign(it.value)}</span>
            </div>
          );
        })}
      </div>
      <div className="legend">
        <span><i style={{ background: '#2bb673' }} /> menaikkan prediksi</span>
        <span><i style={{ background: '#e5534b' }} /> menurunkan prediksi</span>
      </div>
      <details style={{ fontSize: 12 }}>
        <summary className="muted" style={{ cursor: 'pointer' }}>Detail teknis</summary>
        <p className="muted" style={{ marginTop: 6 }}>
          Titik acuan {fmt(base_value)} + jumlah pengaruh {sign(sum)} = prediksi {fmt(prediction)}.
          Pengaruh dihitung dengan pendekatan mirip SHAP (satu faktor dimasukkan sekali waktu), sehingga berupa perkiraan.
          Hanya delapan faktor teratas yang ditampilkan.
        </p>
      </details>
    </div>
  );
}
