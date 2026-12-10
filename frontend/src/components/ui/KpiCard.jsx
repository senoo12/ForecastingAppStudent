/* Kartu KPI dengan aksen atas, meniru .kpi pada mockup prototipe.html.
   accent: '' (primer/biru) | 'k2' (hijau) | 'k3' (kuning) | 'k4' (merah). */
export default function KpiCard({ value, label, accent = '' }) {
  return (
    <div className={`kpi ${accent}`.trim()}>
      <b>{value}</b>
      <span>{label}</span>
    </div>
  );
}

export function KpiRow({ children }) {
  return <div className="kpis">{children}</div>;
}
