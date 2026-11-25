import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import AppShell from '../../components/shell/AppShell.jsx';
import Tabs from '../../components/ui/Tabs.jsx';
import TrendChart from '../../components/ui/TrendChart.jsx';
import CategoryBadge from '../../components/ui/CategoryBadge.jsx';
import ModelSelect, { sortModels } from '../../components/ui/ModelSelect.jsx';
import ForecastResultPanel from '../shared/ForecastResultPanel.jsx';
import { fmt, fmtInt } from '../../lib/format.js';
import { toast } from '../../lib/toast.js';
import { schoolsApi, modelsApi, forecastApi } from '../../services/api.js';

const MAX_SCHOOLS = 50;

export default function ForecastKemendikbud() {
  useEffect(() => { document.title = 'Forecast · EduCast'; }, []);
  const [params] = useSearchParams();
  const [scope, setScope] = useState('national');
  const [models, setModels] = useState([]);
  const [modelId, setModelId] = useState(null);
  const [query, setQuery] = useState('');
  const [options, setOptions] = useState([]);
  const [selected, setSelected] = useState([]); // [{id, name}]
  const [preview, setPreview] = useState(null);
  const [stale, setStale] = useState(true);
  const [run, setRun] = useState(null);
  const [summary, setSummary] = useState(null);
  const [activeTab, setActiveTab] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => { modelsApi.list().then(list => { setModels(list); setModelId(sortModels(list)[0]?.id); }).catch(() => {}); }, []);

  useEffect(() => {
    const preselect = params.get('school_id');
    if (preselect) {
      setScope('schools');
      schoolsApi.get(preselect).then(s => setSelected([{ id: s.id, name: s.name }])).catch(() => {});
    }
  }, [params]);

  useEffect(() => {
    if (!query.trim()) { setOptions([]); return; }
    const t = setTimeout(() => { schoolsApi.list({ q: query, per_page: 10 }).then(r => setOptions(r.data)).catch(() => {}); }, 300);
    return () => clearTimeout(t);
  }, [query]);

  const schoolIds = selected.map(s => s.id);
  useEffect(() => {
    setStale(true); setRun(null); setSummary(null);
    if (scope === 'schools' && schoolIds.length === 0) { setPreview(null); return; }
    forecastApi.previewTrend(scope, scope === 'schools' ? schoolIds : undefined).then(setPreview).catch(() => setPreview(null));
  }, [scope, selected.length]);

  const addSchool = s => { if (!selected.find(x => x.id === s.id)) setSelected(sel => [...sel, { id: s.id, name: s.name }]); setQuery(''); setOptions([]); };
  const removeSchool = id => setSelected(sel => sel.filter(s => s.id !== id));

  const canRun = modelId && (scope === 'national' || selected.length > 0);

  const doForecast = async () => {
    setBusy(true);
    try {
      const body = scope === 'national' ? { scope, model_id: modelId } : { scope, model_id: modelId, school_ids: schoolIds };
      const detail = await forecastApi.runKemen(body);
      setRun(detail);
      setStale(false);
      setActiveTab(scope === 'schools' ? detail.results[0]?.school?.id : 'national');
      if (scope === 'schools') forecastApi.summary(detail.id).then(setSummary).catch(() => {});
      toast('Forecast selesai.', 'success');
    } catch (e) {
      toast(e.message);
    } finally { setBusy(false); }
  };

  const yearNow = preview?.series?.[0]?.years?.at(-1)?.year;

  return (
    <AppShell nav="k-forecast">
      <h1>Forecast</h1>
      <p className="lead">Forecast literasi (LIT) dan numerasi (NUM) untuk setiap sekolah yang dipilih, atau satu Indonesia dengan rata-rata seluruh data di database.</p>

      <div className="card stack">
        <h3 className="card-t">Pengaturan forecast</h3>
        <div className="field">
          <label>Cakupan</label>
          <div className="seg">
            <button type="button" className={scope === 'national' ? 'on' : ''} onClick={() => { setScope('national'); setSelected([]); }}>Satu Indonesia</button>
            <button type="button" className={scope === 'schools' ? 'on' : ''} onClick={() => setScope('schools')}>Banyak sekolah</button>
          </div>
        </div>
        <div className="field" style={{ maxWidth: 280 }}>
          <label htmlFor="model">Model</label>
          <ModelSelect models={models} value={modelId} onChange={id => { setModelId(id); setStale(true); }} />
        </div>

        {scope === 'schools' && (
          <div className="field">
            <label>Cari sekolah atau provinsi</label>
            <input value={query} onChange={e => setQuery(e.target.value)} placeholder="Nama sekolah atau provinsi" />
            {options.length > 0 && (
              <div className="card" style={{ padding: 6, marginTop: -8 }}>
                {options.map(s => <div key={s.id} className="pop-item" style={{ cursor: 'pointer' }} onClick={() => addSchool(s)}>{s.name}</div>)}
              </div>
            )}
            <div className="tags" style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 6 }}>
              {selected.map(s => (
                <span key={s.id} className="pill act">{s.name} <button type="button" onClick={() => removeSchool(s.id)} style={{ background: 'none', border: 0, color: '#fff', cursor: 'pointer', marginLeft: 4 }}>&times;</button></span>
              ))}
            </div>
            {selected.length > MAX_SCHOOLS && <p className="err">Pilihan lebih dari {MAX_SCHOOLS} sekolah; forecast dapat memakan waktu lebih lama.</p>}
          </div>
        )}

        <div className="actions" style={{ alignItems: 'center' }}>
          <button type="button" className="btn" disabled={busy || !canRun} onClick={doForecast}>
            {run ? 'Forecast ulang' : scope === 'national' ? `Forecast Indonesia tahun ${(yearNow ?? 0) + 1}` : `Forecast ${selected.length} sekolah tahun ${(yearNow ?? 0) + 1}`}
          </button>
          {run && stale && <span className="pill md">Pengaturan berubah, tekan Forecast ulang</span>}
        </div>
      </div>

      <div className="card stack">
        <h3 className="card-t">Tren Literasi dan Numerasi per tahun – {scope === 'national' ? 'Satu Indonesia' : 'Sekolah terpilih'}</h3>
        {!preview || preview.scope !== scope ? <p className="muted">Pilih cakupan dan sekolah untuk melihat grafik.</p> : scope === 'national' ? (
          <TrendChart points={preview.series[0].years} predicted={run && !stale ? { year: run.results[0].target_year, lit: run.results[0].lit.predicted, num: run.results[0].num.predicted } : undefined} />
        ) : (
          <div className="stack">
            <Tabs tabs={preview.series.map(s => [s.school.id, s.school.name])} active={preview.series[0]?.school.id} onChange={() => {}} />
            {preview.series.map(s => {
              const r = run && !stale ? run.results.find(x => x.school.id === s.school.id) : null;
              return (
                <div key={s.school.id} className="stack">
                  <TrendChart points={s.years} predicted={r ? { year: r.target_year, lit: r.lit.predicted, num: r.num.predicted } : undefined} />
                </div>
              );
            }).slice(0, 1)}
          </div>
        )}
        <p className="note muted" style={{ fontSize: 12 }}>Data dari database. Grafik memakai {preview?.school_count ?? 0} sekolah.</p>
      </div>

      {run && !stale && (
        scope === 'national' ? (
          <div className="stack">
            <h3 className="card-t">Satu Indonesia (rata-rata {run.school_count ?? ''} sekolah)</h3>
            <ForecastResultPanel runId={run.id} result={run.results[0]} />
          </div>
        ) : (
          <div className="stack">
            {summary && (
              <div className="card stack">
                <h3 className="card-t">Perbandingan</h3>
                <div className="stats">
                  <div className="stat"><span className="v">{fmtInt(summary.school_count)}</span><span className="l">Sekolah</span></div>
                  <div className="stat"><span className="v">{fmtInt(summary.up_count)}</span><span className="l">Naik</span></div>
                  <div className="stat"><span className="v">{fmtInt(summary.down_count)}</span><span className="l">Turun</span></div>
                </div>
                <div className="tablewrap">
                  <table>
                    <thead><tr><th>Sekolah</th><th>{summary.rows[0]?.last_year}</th><th>LIT pred.</th><th>NUM pred.</th><th>Kategori</th><th>Tren</th></tr></thead>
                    <tbody>
                      {summary.rows.map(r => (
                        <tr key={r.result_id} style={{ cursor: 'pointer' }} onClick={() => setActiveTab(r.school.id)}>
                          <td>{r.school.name}</td><td>{r.last_year}</td>
                          <td>{fmt(r.lit_last)} → {fmt(r.lit_predicted)}</td><td>{fmt(r.num_last)} → {fmt(r.num_predicted)}</td>
                          <td><CategoryBadge value={r.category} /></td><td>{r.trend === 'naik' ? '▲ Naik' : '▼ Turun'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
            <Tabs tabs={run.results.map(r => [r.school.id, r.label || r.school.name])} active={activeTab} onChange={setActiveTab} />
            {run.results.filter(r => r.school.id === activeTab).map(r => <ForecastResultPanel key={r.id} runId={run.id} result={r} />)}
          </div>
        )
      )}
    </AppShell>
  );
}
