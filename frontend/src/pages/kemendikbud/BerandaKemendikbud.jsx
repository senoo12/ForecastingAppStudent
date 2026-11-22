import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import AppShell from '../../components/shell/AppShell.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import { fmt, fmtInt } from '../../lib/format.js';
import { analyticsApi } from '../../services/api.js';

export default function BerandaKemendikbud() {
  useEffect(() => { document.title = 'Beranda · EduCast'; }, []);
  const [target, setTarget] = useState('lit');
  const [overview, setOverview] = useState({ data: null, loading: true, error: null });

  useEffect(() => {
    setOverview({ data: null, loading: true, error: null });
    analyticsApi.overview(target).then(data => setOverview({ data, loading: false, error: null })).catch(e => setOverview({ data: null, loading: false, error: e.message }));
  }, [target]);

  return (
    <AppShell nav="k-beranda" dark>
      <h1>Beranda</h1>
      <p className="lead">Pantau, prediksi, dan rencanakan peningkatan mutu pendidikan dengan data dan AI.</p>

      <select value={target} onChange={e => setTarget(e.target.value)} style={{ maxWidth: 220 }}>
        <option value="lit">Literasi</option>
        <option value="num">Numerasi</option>
      </select>

      {overview.error ? <ErrorState message={overview.error} /> : overview.data && (
        <div className="kpis">
          <div className="kpi"><b>{fmtInt(overview.data.total_schools)}</b><span>Total sekolah di Indonesia</span></div>
          <div className="kpi k2"><b>{fmt(overview.data.stable_or_up_percent, 0)}%</b><span>Sekolah dengan prediksi stabil/meningkat</span></div>
          <div className="kpi k3"><b>{fmt(overview.data.declining_percent, 0)}%</b><span>Sekolah berisiko menurun</span></div>
          <div className="kpi k4"><b>{fmt(overview.data.special_attention_percent, 0)}%</b><span>Perlu perhatian khusus</span></div>
        </div>
      )}

      <div className="banner stack">
        <h2 style={{ fontSize: 24, fontWeight: 700, lineHeight: 1.3, maxWidth: 640 }}>
          Gunakan kekuatan data untuk masa depan pendidikan Indonesia yang lebih baik.
        </h2>
        <p className="lead" style={{ maxWidth: 640 }}>
          Aplikasi ini memanfaatkan data Rapor Pendidikan, Asesmen Nasional, dan Dapodik untuk memprediksi
          capaian sekolah serta memberikan rekomendasi yang relevan.
        </p>
        <Link className="btn invert" to="/k-analisis" style={{ alignSelf: 'flex-start' }}>Mulai Analisis →</Link>
      </div>
    </AppShell>
  );
}
