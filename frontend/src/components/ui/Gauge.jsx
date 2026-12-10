import { fmt } from '../../lib/format.js';
import { categoryMeta } from '../../lib/category.js';

const COLOR = { ok: '#2bb673', md: '#f2c94c', or: '#f2994a', hi: '#e5534b' };

/* Gauge lingkar 0-100 untuk satu skor prediksi. */
export default function Gauge({ score, size = 120 }) {
  const { cls } = categoryMeta(score);
  const r = size / 2 - 10, c = size / 2, circ = 2 * Math.PI * r;
  const frac = Math.max(0, Math.min(100, score)) / 100;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`Skor ${fmt(score)}`}>
      <circle cx={c} cy={c} r={r} fill="none" stroke="var(--soft)" strokeWidth="10" />
      <circle cx={c} cy={c} r={r} fill="none" stroke={COLOR[cls]} strokeWidth="10" strokeLinecap="round"
        strokeDasharray={`${circ * frac} ${circ}`} transform={`rotate(-90 ${c} ${c})`} />
      <text x={c} y={c + 7} textAnchor="middle" fontSize={size / 5} fontWeight="700" fill="var(--text)">{fmt(score)}</text>
    </svg>
  );
}
