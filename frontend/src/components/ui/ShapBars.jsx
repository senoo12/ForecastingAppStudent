import { fmt, sign } from '../../lib/format.js';

/* explanation: {target, base_value, prediction, items:[{feature, value}]}.
   base_value + Σ items.value = prediction. Positif (hijau) menaikkan prediksi, negatif (merah) menurunkan. */
export default function ShapBars({ explanation }) {
  const { base_value, prediction, items } = explanation;
  const sum = items.reduce((a, it) => a + it.value, 0);
  const maxAbs = Math.max(...items.map(it => Math.abs(it.value)), 1e-6);

  return (
    <div className="stack" style={{ gap: 10 }}>
      <p className="muted" style={{ fontSize: 13 }}>
        Base value {fmt(base_value)} + &Sigma; SHAP {sign(sum)} = prediksi {fmt(prediction)}
      </p>
      <div>
        {items.map(it => {
          const pct = (Math.abs(it.value) / maxAbs) * 50;
          const positive = it.value >= 0;
          return (
            <div className="shap-row" key={it.feature}>
              <span className="feat">{it.feature}</span>
              <div className="shap-track">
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
    </div>
  );
}
