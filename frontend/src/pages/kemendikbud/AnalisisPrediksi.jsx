import { useEffect, useState } from 'react';
import AppShell from '../../components/shell/AppShell.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import CategoryBadge from '../../components/ui/CategoryBadge.jsx';
import { fmt, fmtInt } from '../../lib/format.js';
import { categoryMeta } from '../../lib/category.js';
import { analyticsApi } from '../../services/api.js';

const CAT_COLOR = { sangat_baik: '#2bb673', baik: '#8bc34a', sedang: '#f2c94c', kurang: '#f2994a', perlu_perhatian: '#e5534b' };

export default function AnalisisPrediksi() {
  useEffect(() => { document.title = 'Analisis & Prediksi · EduCast'; }, []);
  const [target, setTarget] = useState('lit');
  const [sortDir, setSortDir] = useState('desc');
  const [dist, setDist] = useState({ data: null, loading: true, error: null });
  const [prov, setProv] = useState({ data: null, loading: true, error: null });

  useEffect(() => {
    setDist({ data: null, loading: true, error: null });
    analyticsApi.distribution(target).then(data => setDist({ data, loading: false, error: null })).catch(e => setDist({ data: null, loading: false, error: e.message }));
    setProv({ data: null, loading: true, error: null });
    analyticsApi.provinces(target, undefined, 40).then(data => setProv({ data, loading: false, error: null })).catch(e => setProv({ data: null, loading: false, error: e.message }));
  }, [target]);

  const sorted = prov.data ? [...prov.data].sort((a, b) => sortDir === 'desc' ? b.score - a.score : a.score - b.score) : [];

  return (
    <AppShell nav="k-analisis">
      <h1>Analisis &amp; Prediksi</h1>
      <p className="lead">Sebaran kategori prediksi literasi dan numerasi sekolah di seluruh Indonesia.</p>

      <div className="cols" style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: 16 }}>
        <div className="card stack">
          <label>Target prediksi</label>
          <select value={target} onChange={e => setTarget(e.target.value)} style={{ maxWidth: 220 }}>
            <option value="lit">Literasi</option>
            <option value="num">Numerasi</option>
          </select>
          <h3 className="card-t">Sebaran kategori prediksi</h3>
          {dist.error ? <ErrorState message={dist.error} /> : !dist.data ? null : (
            <div>
              {dist.data.buckets.map(b => (
                <div key={b.category} className="row" style={{ gap: 10, margin: '8px 0', alignItems: 'center' }}>
                  <span style={{ width: 140, flexShrink: 0, fontSize: 13 }}>{categoryMeta(b.category).label}</span>
                  <div style={{ flex: 1, height: 10, background: 'var(--soft)', borderRadius: 4 }}>
                    <div style={{ width: `${b.percent}%`, height: '100%', borderRadius: 4, background: CAT_COLOR[b.category] }} />
                  </div>
                  <b style={{ width: 70, textAlign: 'right', fontSize: 13 }}>{b.percent}% ({fmtInt(b.count)})</b>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card stack">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 className="card-t">Peringkat provinsi</h3>
            <button type="button" className="btn sec sm" onClick={() => setSortDir(d => d === 'desc' ? 'asc' : 'desc')}>
              Urutkan: {sortDir === 'desc' ? 'Tertinggi' : 'Terendah'}
            </button>
          </div>
          {prov.error ? <ErrorState message={prov.error} /> : (
            <div className="tablewrap">
              <table>
                <thead><tr><th>Peringkat</th><th>Provinsi</th><th>Skor</th><th>Kategori</th><th>Jumlah sekolah</th></tr></thead>
                <tbody>
                  {sorted.map((p, i) => (
                    <tr key={p.province.id}><td>{i + 1}</td><td>{p.province.name}</td><td>{fmt(p.score)}</td><td><CategoryBadge value={p.category} /></td><td>{fmtInt(p.school_count)}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
