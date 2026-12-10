import { useEffect, useState } from 'react';
import Tabs from '../../components/ui/Tabs.jsx';
import Gauge from '../../components/ui/Gauge.jsx';
import ShapBars from '../../components/ui/ShapBars.jsx';
import CategoryBadge from '../../components/ui/CategoryBadge.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import Icon from '../../components/Icon.jsx';
import { fmt, sign } from '../../lib/format.js';
import { TARGET_LABEL } from '../../lib/category.js';
import { forecastApi } from '../../services/api.js';

const TABS = [['hasil', 'Hasil forecast'], ['shap', 'SHAP'], ['rekom', 'Rekomendasi']];
const PRIORITY_CLS = { tinggi: 'hi', sedang: 'md' };

/* Dipakai di BerandaSekolah dan ForecastKemendikbud (hasil scope national) — satu ForecastResult. */
export default function ForecastResultPanel({ runId, result }) {
  const [tab, setTab] = useState('hasil');
  const [shap, setShap] = useState({ data: null, loading: false, error: null });
  const [rekom, setRekom] = useState({ data: null, loading: false, error: null });

  useEffect(() => {
    if (tab === 'shap' && !shap.data && !shap.loading) {
      setShap(s => ({ ...s, loading: true }));
      forecastApi.shap(runId, result.id).then(data => setShap({ data, loading: false, error: null })).catch(e => setShap({ data: null, loading: false, error: e.message }));
    }
    if (tab === 'rekom' && !rekom.data && !rekom.loading) {
      setRekom(s => ({ ...s, loading: true }));
      forecastApi.recommendations(runId, result.id).then(data => setRekom({ data, loading: false, error: null })).catch(e => setRekom({ data: null, loading: false, error: e.message }));
    }
  }, [tab, runId, result.id]);

  return (
    <div className="card stack">
      <Tabs tabs={TABS} active={tab} onChange={setTab} />

      {tab === 'hasil' && (
        <div className="stack">
          <div className="row equal">
            {['lit', 'num'].map(t => {
              const p = result[t];
              return (
                <div key={t} className="card pred-card grow1 stack" style={{ gap: 10 }}>
                  <h3 className="card-t">Prediksi {TARGET_LABEL[t]} {result.target_year}</h3>
                  <div className="gauge-wrap">
                    <Gauge score={p.predicted} />
                    <div>
                      <CategoryBadge value={p.category} />
                      <p className="muted" style={{ fontSize: 13, marginTop: 6 }}>{result.last_year}: {fmt(p.last)} ({sign(p.delta)} dari {result.last_year})</p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
          {result.focus_target && (
            <div className="alert warn"><span className="ico"><Icon name="alert" /></span><div className="b">Fokus utama: {TARGET_LABEL[result.focus_target]} perlu mendapat perhatian lebih.</div></div>
          )}
        </div>
      )}

      {tab === 'shap' && (
        shap.error ? <ErrorState message={shap.error} /> : !shap.data ? null : (
          <div className="row equal">
            {['lit', 'num'].map(t => (
              <div key={t} className="card grow1 stack">
                <h3 className="card-t">SHAP {TARGET_LABEL[t]} {result.target_year}</h3>
                <ShapBars explanation={shap.data[t]} />
              </div>
            ))}
          </div>
        )
      )}

      {tab === 'rekom' && (
        rekom.error ? <ErrorState message={rekom.error} /> : !rekom.data ? null : (
          <div className="stack">
            {rekom.data.focus_target && (
              <div className="alert warn"><span className="ico"><Icon name="alert" /></span><div className="b">Fokus utama: {TARGET_LABEL[rekom.data.focus_target]} perlu mendapat perhatian lebih.</div></div>
            )}
            {rekom.data.items.map((r, i) => (
              <div key={i} className="row" style={{ gap: 14, padding: '10px 0', borderBottom: i < rekom.data.items.length - 1 ? '1px solid var(--border)' : 0, alignItems: 'flex-start' }}>
                <span className="avatar" style={{ width: 28, height: 28, fontSize: 12, display: 'grid', placeItems: 'center' }}>{i + 1}</span>
                <div style={{ flex: 1 }}>
                  <b>{r.title}</b>
                  <p className="muted" style={{ fontSize: 13, margin: '2px 0 0' }}>{r.description}</p>
                </div>
                <span className={`pill ${PRIORITY_CLS[r.priority]}`}>Prioritas {r.priority === 'tinggi' ? 'Tinggi' : 'Sedang'}</span>
              </div>
            ))}
          </div>
        )
      )}
    </div>
  );
}
