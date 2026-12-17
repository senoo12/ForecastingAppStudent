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
import SimulationPanel from './SimulationPanel.jsx';

const TABS = [['hasil', 'Hasil forecast'], ['shap', 'Faktor yang memengaruhi'], ['rekom', 'Rekomendasi'], ['simulasi', 'Simulasi skenario']];
const PRIORITY = { tinggi: ['hi', 'Prioritas Tinggi'], sedang: ['md', 'Prioritas Sedang'], rendah: ['or', 'Prioritas Rendah'] };
const KEKUATAN_CLS = { sedang: 'md', 'lemah-sedang': 'or', lemah: 'or', 'sangat lemah': 'hi' };

function Rekomendasi({ data }) {
  return (
    <div className="stack">
      {data.focus_target && (
        <div className="alert warn"><span className="ico"><Icon name="alert" /></span><div className="b">Fokus utama: {TARGET_LABEL[data.focus_target]} perlu mendapat perhatian lebih.</div></div>
      )}
      {data.ringkasan && (
        <div className="callout"><div>
          {['lit', 'num'].map(t => data.ringkasan[t] && <p key={t} style={{ margin: '0 0 6px' }}>{data.ringkasan[t]}</p>)}
        </div></div>
      )}

      {data.faktor_utama && (
        <div className="row equal">
          {['lit', 'num'].map(t => (data.faktor_utama[t]?.length > 0) && (
            <div key={t} className="card grow1 stack" style={{ gap: 6 }}>
              <b>Faktor paling menentukan prediksi {TARGET_LABEL[t].toLowerCase()}</b>
              <ol style={{ margin: 0, paddingLeft: 18 }}>
                {data.faktor_utama[t].map(f => <li key={f.kode} className="muted" style={{ fontSize: 13, marginBottom: 4 }}>{f.kalimat}</li>)}
              </ol>
            </div>
          ))}
        </div>
      )}

      {data.items.map((r, i) => {
        const [cls, text] = PRIORITY[r.priority] || PRIORITY.sedang;
        return (
          <div key={i} className="card stack" style={{ gap: 10 }}>
            <div className="row" style={{ gap: 12, alignItems: 'flex-start' }}>
              <span className="avatar" style={{ width: 28, height: 28, fontSize: 12, display: 'grid', placeItems: 'center' }}>{i + 1}</span>
              <div style={{ flex: 1 }}>
                <b>{r.title}</b>
                <p className="muted" style={{ fontSize: 13, margin: '4px 0 0' }}>{r.description}</p>
              </div>
              <span className={`pill ${cls}`}>{text}</span>
            </div>

            {r.target?.length > 0 && (
              <p style={{ fontSize: 13, margin: 0 }}>
                <b>Perkiraan poin yang tertahan:</b>{' '}
                {r.target.map(t => `${TARGET_LABEL[t]} ${sign(r.dampak[t])}`).join(', ')}
              </p>
            )}

            {r.indikator?.length > 0 && (
              <details style={{ fontSize: 13 }}>
                <summary style={{ cursor: 'pointer' }}>Indikator yang mendasari</summary>
                <ul className="bullets" style={{ marginTop: 6 }}>
                  {r.indikator.map(ind => (
                    <li key={ind.kode}>
                      {ind.label}
                      {ind.nilai && ind.pembanding && ind.posisi ? `: ${ind.nilai}, ${ind.posisi} nilai tengah sekolah lain (${ind.pembanding})` : ind.posisi ? `: ${ind.posisi} nilai tengah sekolah lain` : ind.nilai ? `: ${ind.nilai}` : ''}
                      {ind.arah_belum_pasti ? ' · arah baik/buruk perlu dikonfirmasi' : ''}
                      {!ind.dapat_diubah_sekolah ? ' · konteks, tidak dapat diubah sekolah' : ''}
                    </li>
                  ))}
                </ul>
              </details>
            )}

            {r.bukti?.length > 0 && (
              <details style={{ fontSize: 13 }}>
                <summary style={{ cursor: 'pointer' }}>Dasar bukti ({r.bukti.length} studi)</summary>
                <div className="stack" style={{ gap: 8, marginTop: 6 }}>
                  {r.bukti.map(b => (
                    <div key={b.nomor}>
                      <span className={`pill ${KEKUATAN_CLS[b.kekuatan] || 'or'}`} style={{ marginRight: 8 }}>Bukti {b.kekuatan}</span>
                      <b>{b.rujukan}</b>
                      <p className="muted" style={{ margin: '2px 0 0' }}>Jenjang: {b.jenjang}. {b.jenis}. {b.temuan}</p>
                    </div>
                  ))}
                </div>
              </details>
            )}
            {r.catatan && <p className="muted" style={{ fontSize: 12, margin: 0 }}>{r.catatan}</p>}
          </div>
        );
      })}

      {data.kekuatan?.length > 0 && (
        <div className="card stack" style={{ gap: 6 }}>
          <b>Yang sudah baik dan perlu dipertahankan</b>
          {data.kekuatan.map(k => <p key={k.title} className="muted" style={{ fontSize: 13, margin: 0 }}><b>{k.title}.</b> {k.description}</p>)}
        </div>
      )}
      {data.konteks?.length > 0 && (
        <div className="card stack" style={{ gap: 6 }}>
          <b>Faktor konteks</b>
          {data.konteks.map(k => <p key={k.label} className="muted" style={{ fontSize: 13, margin: 0 }}>{k.kalimat}</p>)}
        </div>
      )}
      {data.catatan_umum && <p className="muted" style={{ fontSize: 12 }}>{data.catatan_umum}</p>}
    </div>
  );
}

/* Dipakai di BerandaSekolah dan ForecastKemendikbud (hasil scope national) — satu ForecastResult. */
export default function ForecastResultPanel({ runId, result }) {
  const [tab, setTab] = useState('hasil');
  const [shap, setShap] = useState({ data: null, loading: false, error: null });
  const [rekom, setRekom] = useState({ data: null, loading: false, error: null });

  useEffect(() => {
    setShap({ data: null, loading: false, error: null });
    setRekom({ data: null, loading: false, error: null });
  }, [runId, result.id]);

  useEffect(() => {
    if (tab === 'shap' && !shap.data && !shap.loading && !shap.error) {
      setShap(s => ({ ...s, loading: true }));
      forecastApi.shap(runId, result.id).then(data => setShap({ data, loading: false, error: null })).catch(e => setShap({ data: null, loading: false, error: e.message }));
    }
    if (tab === 'rekom' && !rekom.data && !rekom.loading && !rekom.error) {
      setRekom(s => ({ ...s, loading: true }));
      forecastApi.recommendations(runId, result.id).then(data => setRekom({ data, loading: false, error: null })).catch(e => setRekom({ data: null, loading: false, error: e.message }));
    }
  }, [tab, runId, result.id, shap.data, shap.loading, shap.error, rekom.data, rekom.loading, rekom.error]);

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
                <h3 className="card-t">Faktor yang memengaruhi prediksi {TARGET_LABEL[t]} {result.target_year}</h3>
                <ShapBars explanation={shap.data[t]} />
              </div>
            ))}
          </div>
        )
      )}

      {tab === 'rekom' && (
        rekom.error ? <ErrorState message={rekom.error} /> : !rekom.data ? null : <Rekomendasi data={rekom.data} />
      )}

      {tab === 'simulasi' && (
        <SimulationPanel runId={runId} result={result} />
      )}
    </div>
  );
}
