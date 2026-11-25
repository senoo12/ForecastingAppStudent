import { fmt } from '../../lib/format.js';

/* Grafik garis LIT dan NUM per tahun (SVG, tanpa library), dengan titik prediksi putus-putus
   bila `predicted` diisi. points: YearPoint[] ({year, lit, num}). predicted?: {year, lit, num}. */
export default function TrendChart({ points, predicted, height = 290 }) {
  const years = points.map(p => p.year);
  const vals = points.flatMap(p => [p.lit, p.num]).concat(predicted ? [predicted.lit, predicted.num] : []);
  const lo0 = Math.min(...vals) - 3, hi0 = Math.max(...vals) + 3;
  const step = [2, 4, 5, 10].find(s => (hi0 - lo0) / s <= 6) || 10;
  const lo = Math.max(0, Math.floor(lo0 / step) * step), hi = Math.min(100, Math.ceil(hi0 / step) * step) || hi0;
  const X0 = 56, X1 = 660, Y0 = height - 50, Y1 = 20;
  const n = years.length + (predicted ? 1 : 0);
  const allYears = predicted ? [...years, predicted.year] : years;
  const x = i => n <= 1 ? X0 : X0 + (X1 - X0) * i / (n - 1);
  const y = v => Y0 - (Y0 - Y1) * (v - lo) / (hi - lo || 1);
  const ticks = []; for (let t = lo; t <= hi + 1e-9; t += step) ticks.push(t);
  const font = { fontFamily: 'Plus Jakarta Sans, system-ui, sans-serif' };

  const series = (key, color) => {
    const pts = points.map((p, i) => [x(i), y(p[key])]);
    const last = pts[pts.length - 1];
    const predPt = predicted ? [x(n - 1), y(predicted[key])] : null;
    return (
      <g key={key}>
        <polyline points={pts.map(p => p.join(',')).join(' ')} fill="none" stroke={color} strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
        {predPt && <line x1={last[0]} y1={last[1]} x2={predPt[0]} y2={predPt[1]} stroke={color} strokeWidth="2" strokeDasharray="5 5" opacity="0.7" />}
        <g fill="var(--surface)" stroke={color} strokeWidth="2.5">{pts.map((p, i) => <circle key={i} cx={p[0]} cy={p[1]} r={4.5} />)}</g>
        {predPt && <circle cx={predPt[0]} cy={predPt[1]} r={5.5} fill="var(--surface)" stroke={color} strokeWidth="2.5" strokeDasharray="2 2" />}
      </g>
    );
  };

  return (
    <svg className="chart" viewBox={`0 0 680 ${height}`} role="img" aria-label={`Grafik tren literasi dan numerasi ${years[0]} sampai ${years[years.length - 1]}${predicted ? `, prediksi ${predicted.year}` : ''}`}>
      <g stroke="var(--border)">{ticks.map(t => <line key={t} x1={X0} y1={y(t)} x2={X1} y2={y(t)} />)}</g>
      <g fill="var(--muted)" fontSize="12" style={font} textAnchor="end">{ticks.map(t => <text key={t} x={X0 - 10} y={y(t) + 4}>{fmt(t, 0)}</text>)}</g>
      <g fill="var(--muted)" fontSize="12" style={font} textAnchor="middle">
        {allYears.map((yr, i) => <text key={yr} x={x(i)} y={Y0 + 26} fontWeight={predicted && i === n - 1 ? 700 : 400}>{yr}</text>)}
      </g>
      {series('lit', '#1f4e8c')}
      {series('num', '#2bb673')}
      <g fontSize="12" fill="var(--muted)" style={font}>
        <circle cx={X0} cy={height - 12} r={5} fill="#1f4e8c" /><text x={X0 + 12} y={height - 8}>Literasi</text>
        <circle cx={X0 + 100} cy={height - 12} r={5} fill="#2bb673" /><text x={X0 + 112} y={height - 8}>Numerasi</text>
      </g>
    </svg>
  );
}
