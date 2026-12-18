import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import AppShell from '../../components/shell/AppShell.jsx';
import Tabs from '../../components/ui/Tabs.jsx';
import Gauge from '../../components/ui/Gauge.jsx';
import ShapBars from '../../components/ui/ShapBars.jsx';
import CategoryBadge from '../../components/ui/CategoryBadge.jsx';
import TrendChart from '../../components/ui/TrendChart.jsx';
import EmptyState from '../../components/ui/EmptyState.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import { fmt, sign } from '../../lib/format.js';
import { TARGET_LABEL } from '../../lib/category.js';
import { schoolsApi, metaApi, forecastApi } from '../../services/api.js';
import SimulationPanel from '../shared/SimulationPanel.jsx';

function useDebounced(value, ms) {
  const [v, setV] = useState(value);
  useEffect(() => { const t = setTimeout(() => setV(value), ms); return () => clearTimeout(t); }, [value, ms]);
  return v;
}

export default function CariSekolah() {
  useEffect(() => { document.title = 'Cari Sekolah · EduCast'; }, []);
  const [searchParams] = useSearchParams();
  const initialSchoolId = searchParams.get('school');
  const [q, setQ] = useState('');
  const qd = useDebounced(q, 300);
  const [provinceId, setProvinceId] = useState('');
  const [jenjang, setJenjang] = useState('');
  const [provinces, setProvinces] = useState([]);
  const [list, setList] = useState({ rows: [], loading: false, error: null });
  const [selected, setSelected] = useState(initialSchoolId || null);

  useEffect(() => {
    if (initialSchoolId) setSelected(initialSchoolId);
  }, [initialSchoolId]);

  useEffect(() => { metaApi.provinces().then(setProvinces).catch(() => {}); }, []);
  useEffect(() => {
    if (qd.trim().length < 2) { setList({ rows: [], loading: false, error: null }); return; }
    setList(s => ({ ...s, loading: true }));
    schoolsApi.list({ q: qd, province_id: provinceId || undefined, jenjang: jenjang || undefined, per_page: 20 })
      .then(r => setList({ rows: r.data, loading: false, error: null }))
      .catch(e => setList({ rows: [], loading: false, error: e.message }));
  }, [qd, provinceId, jenjang]);

  return (
    <AppShell nav="k-cari">
      <h1>Cari Sekolah</h1>
      <p className="lead">Cari berdasarkan nama atau NPSN, lalu lihat prediksi Rapor Pendidikan sekolah.</p>

      <div className="card">
        <div className="row" style={{ gap: 12 }}>
          <input placeholder="Nama sekolah atau NPSN" value={q} onChange={e => setQ(e.target.value)} style={{ maxWidth: 320 }} />
          <select value={provinceId} onChange={e => setProvinceId(e.target.value)} style={{ maxWidth: 220 }}>
            <option value="">Semua provinsi</option>
            {provinces.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
          <select value={jenjang} onChange={e => setJenjang(e.target.value)} style={{ maxWidth: 160 }}>
            <option value="">Semua jenjang</option>
            {['ma', 'paket c', 'pps ulya', 'sma', 'smag.k', 'smak', 'smk', 'smtk', 'smagk'].map(j => <option key={j}>{j}</option>)}
          </select>
        </div>

        {list.error ? <ErrorState message={list.error} /> : qd.trim().length < 2 ? (
          <p className="muted" style={{ marginTop: 16 }}>Ketik minimal 2 karakter untuk mencari.</p>
        ) : !list.loading && list.rows.length === 0 ? (
          <p className="muted" style={{ marginTop: 16 }}>Tidak ada sekolah cocok.</p>
        ) : (
          <div style={{ marginTop: 12 }}>
            {list.rows.map(s => (
              <div key={s.id} className="srow" style={{ display: 'flex', justifyContent: 'space-between', gap: 12, padding: '11px 6px', borderBottom: '1px solid var(--border)', cursor: 'pointer' }} onClick={() => setSelected(s.id)}>
                <div>
                  <b>{s.name}</b>
                  <p className="muted" style={{ fontSize: 13, margin: '2px 0 0' }}>{s.region || s.province?.name || '-'} &middot; {s.jenjang || '-'}</p>
                </div>
                {s.latest_prediction ? (
                  <div style={{ textAlign: 'right' }}><div>{fmt(s.latest_prediction.score)}</div><CategoryBadge value={s.latest_prediction.category} /></div>
                ) : <span className="muted" style={{ fontSize: 13, alignSelf: 'center' }}>Belum ada forecast</span>}
              </div>
            ))}
          </div>
        )}
      </div>

      {selected ? <SchoolDetail id={selected} /> : <p className="note muted">Pilih sekolah untuk melihat detail.</p>}
    </AppShell>
  );
}

const TABS = [['ringkasan', 'Ringkasan'], ['prediksi', 'Detail Prediksi'], ['tren', 'Tren Historis'], ['faktor', 'Faktor Dominan'], ['rekom', 'Rekomendasi'], ['simulasi', 'Simulasi Skenario']];

function SchoolDetail({ id }) {
  const [tab, setTab] = useState('ringkasan');
  const [detail, setDetail] = useState({ data: null, loading: true, error: null });
  const [shap, setShap] = useState({ data: null, loading: false, error: null });
  const [rekom, setRekom] = useState({ data: null, loading: false, error: null });

  useEffect(() => { setTab('ringkasan'); setShap({ data: null, loading: false, error: null }); setRekom({ data: null, loading: false, error: null });
    setDetail({ data: null, loading: true, error: null });
    schoolsApi.get(id).then(data => setDetail({ data, loading: false, error: null })).catch(e => setDetail({ data: null, loading: false, error: e.message }));
  }, [id]);

  const fc = detail.data?.latest_forecast;
  useEffect(() => {
    if (!fc) return;
    if (tab === 'prediksi' || tab === 'faktor') {
      if (!shap.data && !shap.loading) {
        setShap(s => ({ ...s, loading: true }));
        forecastApi.shap(fc.run_id, fc.id).then(data => setShap({ data, loading: false, error: null })).catch(e => setShap({ data: null, loading: false, error: e.message }));
      }
    }
    if (tab === 'rekom' && !rekom.data && !rekom.loading) {
      setRekom(r => ({ ...r, loading: true }));
      forecastApi.recommendations(fc.run_id, fc.id).then(data => setRekom({ data, loading: false, error: null })).catch(e => setRekom({ data: null, loading: false, error: e.message }));
    }
  }, [tab, fc]);

  if (detail.loading) return null;
  if (detail.error) return <ErrorState message={detail.error} />;
  const s = detail.data;

  const needsForecast = (tabKey) => !fc && ['prediksi', 'faktor', 'rekom', 'simulasi'].includes(tabKey);

  return (
    <div className="card stack">
      <div>
        <h3 className="card-t">{s.name}</h3>
        <p className="muted" style={{ fontSize: 13 }}>NPSN: {s.npsn} &middot; {s.region || s.province?.name || '-'} &middot; {s.jenjang || '-'} &middot; {s.status || '-'}</p>
      </div>
      <Tabs tabs={TABS} active={tab} onChange={setTab} />

      {needsForecast(tab) ? (
        <EmptyState text="Belum ada forecast untuk sekolah ini." action={<Link className="btn" to={`/k-forecast?school_id=${s.id}`}>Buka Forecast</Link>} />
      ) : tab === 'ringkasan' ? (
        <div className="row equal">
          {['lit', 'num'].map(t => (
            <div key={t} className="card grow1 stack" style={{ gap: 10 }}>
              <h4 className="card-t">Prediksi {TARGET_LABEL[t]} {fc?.target_year ?? ''}</h4>
              {fc ? <div className="gauge-wrap"><Gauge score={fc[t].predicted} /><div><CategoryBadge value={fc[t].category} /><p className="muted" style={{ fontSize: 13 }}>{sign(fc[t].delta)} dari {fc.last_year}</p></div></div> : <p className="muted">Belum ada forecast.</p>}
            </div>
          ))}
        </div>
      ) : tab === 'prediksi' ? (
        <div className="stack">
          <div className="tablewrap">
            <table>
              <thead><tr><th>Target</th><th>{fc.last_year}</th><th>Prediksi {fc.target_year}</th><th>Perubahan</th><th>Kategori</th></tr></thead>
              <tbody>
                {['lit', 'num'].map(t => (
                  <tr key={t}><td>{TARGET_LABEL[t]}</td><td>{fmt(fc[t].last)}</td><td>{fmt(fc[t].predicted)}</td><td style={{ color: fc[t].delta >= 0 ? '#1d6a3e' : '#a3281d' }}>{fc[t].delta >= 0 ? '▲' : '▼'} {sign(fc[t].delta)}</td><td><CategoryBadge value={fc[t].category} /></td></tr>
                ))}
              </tbody>
            </table>
          </div>
          {shap.error ? <ErrorState message={shap.error} /> : shap.data && (
            <div className="card stack">
              <h4 className="card-t">Penjelasan SHAP</h4>
              <p className="muted" style={{ fontSize: 13 }}>Nilai positif menaikkan prediksi, nilai negatif menurunkannya.</p>
              <div className="row equal">
                {['lit', 'num'].map(t => <div key={t} className="grow1"><b>{TARGET_LABEL[t]}</b><ShapBars explanation={shap.data[t]} /></div>)}
              </div>
            </div>
          )}
        </div>
      ) : tab === 'tren' ? (
        <TrendChart points={detail.data.history} />
      ) : tab === 'faktor' ? (
        shap.error ? <ErrorState message={shap.error} /> : !shap.data ? null : (
          <div className="card stack">
            <h4 className="card-t">Faktor yang paling memengaruhi prediksi</h4>
            {['lit', 'num'].map(t => (
              <div key={t}>
                <b>{TARGET_LABEL[t]}</b>
                <ShapBars explanation={shap.data[t]} />
              </div>
            ))}
          </div>
        )
      ) : tab === 'simulasi' ? (
        <SimulationPanel runId={fc.run_id} result={fc} />
      ) : (
        rekom.error ? <ErrorState message={rekom.error} /> : !rekom.data ? null : (
          <div className="stack">
            {rekom.data.items.map((r, i) => (
              <div key={i} className="row" style={{ gap: 14, padding: '10px 0', alignItems: 'flex-start' }}>
                <div style={{ flex: 1 }}><b>{r.title}</b><p className="muted" style={{ fontSize: 13, margin: '2px 0 0' }}>{r.description}</p></div>
                <span className={`pill ${r.priority === 'tinggi' ? 'hi' : 'md'}`}>Prioritas {r.priority === 'tinggi' ? 'Tinggi' : 'Sedang'}</span>
              </div>
            ))}
          </div>
        )
      )}
    </div>
  );
}
