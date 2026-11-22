import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import AppShell from '../../components/shell/AppShell.jsx';
import Icon from '../../components/Icon.jsx';
import TrendChart from '../../components/ui/TrendChart.jsx';
import EmptyState from '../../components/ui/EmptyState.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import ModelSelect, { sortModels } from '../../components/ui/ModelSelect.jsx';
import ForecastResultPanel from '../shared/ForecastResultPanel.jsx';
import { fmt, fmtInt } from '../../lib/format.js';
import { toast } from '../../lib/toast.js';
import { schoolsApi, modelsApi, forecastApi } from '../../services/api.js';

export default function BerandaSekolah() {
  useEffect(() => { document.title = 'Beranda · EduCast'; }, []);

  const [dash, setDash] = useState({ data: null, loading: true, error: null });
  const [models, setModels] = useState([]);
  const [modelId, setModelId] = useState(null);
  const [run, setRun] = useState(null); // ForecastRunDetail aktif (dari dashboard.forecast atau hasil Forecast baru)
  const [stale, setStale] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = () => {
    setDash({ data: null, loading: true, error: null });
    schoolsApi.dashboard().then(data => {
      setDash({ data, loading: false, error: null });
      setRun(data.forecast);
      setStale(false);
      if (data.forecast) setModelId(data.forecast.model.id);
    }).catch(e => setDash({ data: null, loading: false, error: e.message }));
  };
  useEffect(load, []);
  useEffect(() => { modelsApi.list().then(list => { setModels(list); if (!modelId && list.length) setModelId(sortModels(list)[0].id); }).catch(() => {}); }, []);

  if (dash.loading) return <AppShell nav="s-beranda"><p className="muted">Memuat...</p></AppShell>;
  if (dash.error) return <AppShell nav="s-beranda"><ErrorState message={dash.error} onRetry={load} /></AppShell>;
  const d = dash.data;

  const doForecast = async () => {
    setBusy(true);
    try {
      const detail = await forecastApi.runSchool(modelId);
      setRun(detail);
      setStale(false);
      toast('Forecast selesai.', 'success');
    } catch (e) {
      toast(e.message);
    } finally { setBusy(false); }
  };

  const yearRange = d.first_year ? `${d.first_year}–${d.last_year}` : '-';

  return (
    <AppShell nav="s-beranda">
      <h1>Beranda</h1>
      <p className="lead">Pantau tren literasi (LIT) dan numerasi (NUM) sekolah Anda per tahun, lalu forecast tahun berikutnya.</p>

      <div className="kpis">
        <div className="kpi"><b>{fmtInt(d.student_count)}</b><span>Siswa dalam data</span></div>
        <div className="kpi k2"><b>{yearRange}</b><span>Tahun data</span></div>
        <div className="kpi k3"><b>{d.last_lit != null ? fmt(d.last_lit) : '-'}</b><span>Rata-rata literasi tahun terakhir</span></div>
        <div className="kpi k4"><b>{d.last_num != null ? fmt(d.last_num) : '-'}</b><span>Rata-rata numerasi tahun terakhir</span></div>
      </div>

      {d.student_count === 0 ? (
        <EmptyState icon="db" title="Belum ada data" text="Unggah data rapor sekolah Anda terlebih dahulu." action={<Link className="btn" to="/s-data">Buka Data Sekolah</Link>} />
      ) : (
        <>
          <div className="card stack">
            <h3 className="card-t">Pengaturan forecast</h3>
            <div className="row" style={{ alignItems: 'flex-end', gap: 16 }}>
              <div className="field" style={{ minWidth: 220 }}>
                <label htmlFor="model">Model</label>
                <ModelSelect models={models} value={modelId} onChange={id => { setModelId(id); if (run) setStale(true); }} />
              </div>
              <button type="button" className="btn" disabled={busy || !modelId} onClick={doForecast}>
                {run ? 'Forecast ulang' : `Forecast tahun ${d.last_year + 1}`}
              </button>
              {stale && <span className="pill md">Pengaturan berubah, tekan Forecast ulang</span>}
            </div>
          </div>

          <div className="card stack">
            <h3 className="card-t">Tren Literasi dan Numerasi per tahun</h3>
            {d.warnings?.includes('short_history') && (
              <div className="alert warn"><span className="ico"><Icon name="alert" /></span><div className="b">Data kurang dari 3 tahun, hasil kurang andal.</div></div>
            )}
            <TrendChart points={d.years} predicted={run && !stale ? { year: run.results[0].target_year, lit: run.results[0].lit.predicted, num: run.results[0].num.predicted } : undefined} />
          </div>

          {run && !stale ? (
            <ForecastResultPanel runId={run.id} result={run.results[0]} />
          ) : stale ? (
            <div className="callout">Data atau pengaturan berubah, tekan Forecast ulang.</div>
          ) : null}
        </>
      )}
    </AppShell>
  );
}
