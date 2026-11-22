import { useEffect, useMemo, useState } from 'react';
import AppShell from '../../components/shell/AppShell.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import CategoryBadge from '../../components/ui/CategoryBadge.jsx';
import { fmt, fmtInt } from '../../lib/format.js';
import { categoryMeta } from '../../lib/category.js';
import { metaApi, analyticsApi } from '../../services/api.js';

const CAT_COLOR = { sangat_baik: '#2bb673', baik: '#8bc34a', sedang: '#f2c94c', kurang: '#f2994a', perlu_perhatian: '#e5534b' };
const LEGEND = [['sangat_baik', 'Sangat Baik (≥85)'], ['baik', 'Baik (70–85)'], ['sedang', 'Sedang (55–70)'], ['kurang', 'Kurang (40–55)'], ['perlu_perhatian', 'Perlu Perhatian (<40)']];
const W = 760, H = 320;

/* Proyeksi sederhana lon/lat -> SVG (tanpa library peta), sesuai doc §3.5. */
function project(geojson) {
  let minLon = Infinity, maxLon = -Infinity, minLat = Infinity, maxLat = -Infinity;
  const walk = coords => {
    if (typeof coords[0] === 'number') { const [lon, lat] = coords; if (lon < minLon) minLon = lon; if (lon > maxLon) maxLon = lon; if (lat < minLat) minLat = lat; if (lat > maxLat) maxLat = lat; return; }
    coords.forEach(walk);
  };
  geojson.features.forEach(f => walk(f.geometry.coordinates));
  const sx = W / (maxLon - minLon), sy = H / (maxLat - minLat);
  const s = Math.min(sx, sy);
  const toXY = ([lon, lat]) => [(lon - minLon) * s, H - (lat - minLat) * s];

  const ring = r => 'M' + r.map(toXY).map(p => p.join(',')).join('L') + 'Z';
  const pathOf = geom => geom.type === 'Polygon' ? geom.coordinates.map(ring).join(' ') : geom.coordinates.map(poly => poly.map(ring).join(' ')).join(' ');
  return geojson.features.map(f => ({ id: f.properties.province_id, name: f.properties.name, d: pathOf(f.geometry) }));
}

export default function PetaWilayah() {
  useEffect(() => { document.title = 'Peta Wilayah · EduCast'; }, []);
  const [target, setTarget] = useState('lit');
  const [geo, setGeo] = useState({ data: null, error: null });
  const [scores, setScores] = useState({ data: null, error: null });
  const [selected, setSelected] = useState(null);
  const [detail, setDetail] = useState(null);

  useEffect(() => { metaApi.provincesGeojson().then(data => setGeo({ data, error: null })).catch(e => setGeo({ data: null, error: e.message })); }, []);
  useEffect(() => { analyticsApi.provinces(target, undefined, 40).then(data => setScores({ data, error: null })).catch(e => setScores({ data: null, error: e.message })); }, [target]);
  useEffect(() => {
    if (selected == null) { setDetail(null); return; }
    analyticsApi.province(selected, target).then(setDetail).catch(() => setDetail(null));
  }, [selected, target]);

  const shapes = useMemo(() => geo.data ? project(geo.data) : [], [geo.data]);
  const scoreMap = useMemo(() => new Map((scores.data || []).map(p => [p.province.id, p])), [scores.data]);

  return (
    <AppShell nav="k-peta">
      <h1>Peta Wilayah</h1>
      <p className="lead">Visualisasi prediksi literasi dan numerasi per provinsi (peta geografis provinsi).</p>

      <select value={target} onChange={e => setTarget(e.target.value)} style={{ maxWidth: 220 }}>
        <option value="lit">Literasi</option>
        <option value="num">Numerasi</option>
      </select>

      <div className="cols" style={{ display: 'grid', gridTemplateColumns: '1.3fr 1fr', gap: 16 }}>
        <div className="card stack">
          {geo.error ? <ErrorState message={geo.error} /> : (
            <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Peta provinsi Indonesia" style={{ width: '100%' }}>
              {shapes.map(s => {
                const sc = scoreMap.get(s.id);
                return (
                  <path key={s.id} d={s.d} fill={sc ? CAT_COLOR[sc.category] : '#dde1e8'} stroke="#fff" strokeWidth="0.5"
                    style={{ cursor: 'pointer' }} onClick={() => setSelected(s.id)}>
                    <title>{s.name}{sc ? ` – ${fmt(sc.score)}` : ' – Belum ada data'}</title>
                  </path>
                );
              })}
            </svg>
          )}
          <p className="note muted" style={{ fontSize: 12 }}>Batas 34 provinsi (sebelum pemekaran Papua). Skor per provinsi adalah data demo.</p>
          <div className="legend">
            {LEGEND.map(([k, label]) => <span key={k}><i style={{ background: CAT_COLOR[k] }} />{label}</span>)}
          </div>
        </div>

        <div className="card stack">
          <h3 className="card-t">Ringkasan wilayah</h3>
          {!detail ? <p className="muted">Klik provinsi pada peta untuk melihat ringkasan.</p> : (
            <div className="stack">
              <div><b>{detail.province.name}</b> <CategoryBadge value={detail.category} /></div>
              <p className="muted" style={{ fontSize: 13 }}>Skor: {fmt(detail.score)} &middot; Jumlah sekolah: {fmtInt(detail.school_count)}</p>
              {detail.distribution?.map(b => (
                <div key={b.category} className="row" style={{ gap: 10, alignItems: 'center', margin: '2px 0' }}>
                  <span style={{ width: 130, fontSize: 13 }}>{categoryMeta(b.category).label}</span>
                  <div style={{ flex: 1, height: 8, background: 'var(--soft)', borderRadius: 4 }}><div style={{ width: `${b.percent}%`, height: '100%', background: CAT_COLOR[b.category], borderRadius: 4 }} /></div>
                  <b style={{ width: 40, textAlign: 'right', fontSize: 13 }}>{b.percent}%</b>
                </div>
              ))}
              <div className="callout">Insight: wilayah dengan skor rendah membutuhkan intervensi terfokus pada literasi dan numerasi.</div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
