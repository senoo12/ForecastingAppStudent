import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import AppShell from '../../components/shell/AppShell.jsx';
import Tabs from '../../components/ui/Tabs.jsx';
import CategoryBadge from '../../components/ui/CategoryBadge.jsx';
import EmptyState from '../../components/ui/EmptyState.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import Icon from '../../components/Icon.jsx';
import { fmt, fmtInt, sign } from '../../lib/format.js';
import { TARGET_LABEL } from '../../lib/category.js';
import { analyticsApi, metaApi } from '../../services/api.js';

const TABS = [
  ['prioritas', 'Rekomendasi Prioritas'],
  ['faktor', 'Faktor yang Memengaruhi'],
  ['praktik', 'Praktik Baik Serupa'],
];

const PRIORITY = {
  tinggi: ['hi', 'Prioritas Tinggi'],
  sedang: ['md', 'Prioritas Sedang'],
  rendah: ['or', 'Prioritas Rendah'],
};

const KEKUATAN_CLS = {
  sedang: 'md',
  'lemah-sedang': 'or',
  lemah: 'or',
  'sangat lemah': 'hi',
};

const ARAH_BADGE = {
  menahan: ['hi', 'Cenderung menahan'],
  menopang: ['ok', 'Cenderung menopang'],
  campuran: ['md', 'Beragam antar sekolah'],
};

const JENJANG_OPTS = ['ma', 'paket c', 'pps ulya', 'sma', 'smag.k', 'smak', 'smk', 'smtk', 'smagk'];

export default function Rekomendasi() {
  useEffect(() => { document.title = 'Rekomendasi · EduCast'; }, []);

  const [tab, setTab] = useState('prioritas');
  const [target, setTarget] = useState('all');
  const [provinceId, setProvinceId] = useState('');
  const [jenjang, setJenjang] = useState('');
  const [provinces, setProvinces] = useState([]);
  const [state, setState] = useState({ data: null, loading: true, error: null });

  useEffect(() => {
    metaApi.provinces().then(setProvinces).catch(() => {});
  }, []);

  const load = useCallback(() => {
    setState(s => ({ data: s.data, loading: true, error: null }));
    analyticsApi.recommendations({
      target,
      province_id: provinceId ? Number(provinceId) : undefined,
      jenjang: jenjang || undefined,
    })
      .then(data => setState({ data, loading: false, error: null }))
      .catch(e => setState({ data: null, loading: false, error: e.message }));
  }, [target, provinceId, jenjang]);

  useEffect(() => { load(); }, [load]);

  const d = state.data;
  const maxFactorShare = d?.factors?.length
    ? Math.max(...d.factors.map(f => f.share_percent), 1)
    : 1;

  return (
    <AppShell nav="k-rekom">
      <h1>Rekomendasi Peningkatan</h1>
      <p className="lead">
        Disusun dari agregasi hasil prediksi dan kontribusi faktor seluruh sekolah yang tercatat
        {d?.year ? ` (target prediksi ${d.year})` : ''}.
      </p>

      {/* Filter cakupan */}
      <div className="card">
        <div className="row" style={{ gap: 12, alignItems: 'flex-end' }}>
          <div className="field" style={{ minWidth: 200 }}>
            <label htmlFor="rec-target">Target prediksi</label>
            <select id="rec-target" value={target} onChange={e => setTarget(e.target.value)}>
              <option value="all">Literasi &amp; Numerasi</option>
              <option value="lit">Literasi saja</option>
              <option value="num">Numerasi saja</option>
            </select>
          </div>
          <div className="field" style={{ minWidth: 220 }}>
            <label htmlFor="rec-prov">Provinsi</label>
            <select id="rec-prov" value={provinceId} onChange={e => setProvinceId(e.target.value)}>
              <option value="">Semua provinsi (Nasional)</option>
              {provinces.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </div>
          <div className="field" style={{ minWidth: 160 }}>
            <label htmlFor="rec-jenjang">Jenjang</label>
            <select id="rec-jenjang" value={jenjang} onChange={e => setJenjang(e.target.value)}>
              <option value="">Semua jenjang</option>
              {JENJANG_OPTS.map(j => <option key={j} value={j}>{j.toUpperCase()}</option>)}
            </select>
          </div>
          {(target !== 'all' || provinceId || jenjang) && (
            <button
              type="button"
              className="btn sec sm"
              onClick={() => { setTarget('all'); setProvinceId(''); setJenjang(''); }}
            >
              Reset filter
            </button>
          )}
        </div>
      </div>

      {state.error ? (
        <ErrorState message={state.error} onRetry={load} />
      ) : state.loading && !d ? (
        <div className="card">
          <p className="muted"><span className="spin" style={{ marginRight: 8 }} />Menyusun rekomendasi dari data forecast sekolah...</p>
        </div>
      ) : !d || d.summary.school_count === 0 ? (
        <EmptyState
          icon="db"
          title="Belum ada data forecast pada filter ini"
          text="Tidak ditemukan hasil prediksi sekolah yang cocok dengan pilihan provinsi atau jenjang ini. Coba ubah filter atau jalankan forecast terlebih dahulu."
          action={<Link className="btn" to="/k-forecast">Buka Forecast</Link>}
        />
      ) : (
        <>
          {/* Ringkasan KPI */}
          <div className="kpis">
            <div className="kpi">
              <b>{fmtInt(d.summary.school_count)}</b>
              <span>Sekolah dianalisis ({d.scope_label})</span>
            </div>
            <div className="kpi k4">
              <b>{fmt(d.summary.attention_percent)}%</b>
              <span>Kurang / Perlu Perhatian ({fmtInt(d.summary.attention_count)} sekolah)</span>
            </div>
            <div className="kpi k3">
              <b>{fmt(d.summary.declining_percent)}%</b>
              <span>Diprediksi turun ({fmtInt(d.summary.declining_count)} sekolah)</span>
            </div>
            <div className="kpi k2">
              <b>{fmtInt(d.summary.upgraded_count)}</b>
              <span>Sekolah diprediksi naik kategori</span>
            </div>
          </div>

          <div className="card stack">
            <div className="row" style={{ justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
              <Tabs tabs={TABS} active={tab} onChange={setTab} />
              {state.loading && (
                <span className="muted" style={{ fontSize: 12 }}>
                  <span className="spin" style={{ marginRight: 6 }} />Memperbarui...
                </span>
              )}
            </div>

            {tab === 'prioritas' && (
              <div className="stack">
                <div className="callout">
                  <span className="ico"><Icon name="info" /></span>
                  <div>
                    Cakupan <b>{d.scope_label}</b> ({fmtInt(d.summary.school_count)} sekolah): rata-rata prediksi{' '}
                    <b>Literasi {fmt(d.summary.avg_lit)}</b> dan <b>Numerasi {fmt(d.summary.avg_num)}</b>.{' '}
                    Fokus utama: <b>{TARGET_LABEL[d.summary.focus_target]}</b> perlu mendapat perhatian lebih.
                  </div>
                </div>

                {d.priorities.length === 0 ? (
                  <p className="muted">
                    Tidak ada kelompok faktor yang dapat diubah sekolah dan menahan prediksi secara berarti pada cakupan ini.
                  </p>
                ) : (
                  d.priorities.map((r, i) => {
                    const [cls, label] = PRIORITY[r.priority] || PRIORITY.sedang;
                    return (
                      <div key={r.tema} className="card stack" style={{ gap: 10 }}>
                        <div className="row" style={{ gap: 12, alignItems: 'flex-start' }}>
                          <span className="avatar" style={{ width: 28, height: 28, fontSize: 12, display: 'grid', placeItems: 'center' }}>{i + 1}</span>
                          <div style={{ flex: 1 }}>
                            <b>{r.title}</b>
                            <p className="muted" style={{ fontSize: 13, margin: '4px 0 0' }}>{r.description}</p>
                          </div>
                          <span className={`pill ${cls}`}>{label}</span>
                        </div>

                        <div className="row" style={{ gap: 16, fontSize: 13 }}>
                          <span>
                            <b>Sekolah terdampak:</b> {fmtInt(r.affected_schools)} sekolah ({fmt(r.affected_percent)}%)
                          </span>
                          {(target === 'all' || target === 'lit') && r.avg_drag_lit > 0 && (
                            <span><b>Rata-rata tertahan Literasi:</b> -{fmt(r.avg_drag_lit)} poin</span>
                          )}
                          {(target === 'all' || target === 'num') && r.avg_drag_num > 0 && (
                            <span><b>Rata-rata tertahan Numerasi:</b> -{fmt(r.avg_drag_num)} poin</span>
                          )}
                        </div>

                        {r.indikator?.length > 0 && (
                          <details style={{ fontSize: 13 }}>
                            <summary style={{ cursor: 'pointer' }}>Indikator pendorong utama ({r.indikator.length})</summary>
                            <ul className="bullets" style={{ marginTop: 6 }}>
                              {r.indikator.map(ind => (
                                <li key={ind.kode}>
                                  <b>{ind.label}</b> — menahan prediksi pada {fmtInt(ind.affected_schools)} sekolah ({fmt(ind.affected_percent)}%), rata-rata -{fmt(ind.avg_drag)} poin
                                  {!ind.dapat_diubah_sekolah ? ' · konteks latar belakang (dikompensasi lewat program dukungan)' : ''}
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
                  })
                )}

                {d.catatan_umum && <p className="muted" style={{ fontSize: 12 }}>{d.catatan_umum}</p>}
              </div>
            )}

            {tab === 'faktor' && (
              <div className="stack" style={{ gap: 12 }}>
                <p className="muted" style={{ fontSize: 13 }}>
                  Porsi pengaruh relatif tiap faktor berdasarkan agregasi kontribusi (pendekatan SHAP) dari {fmtInt(d.summary.school_count)} sekolah pada cakupan <b>{d.scope_label}</b>.
                </p>
                {d.factors.length === 0 ? (
                  <p className="muted">Belum ada data kontribusi faktor yang tersimpan pada sekolah-sekolah di cakupan ini.</p>
                ) : (
                  d.factors.map(f => {
                    const widthPct = Math.max(4, Math.round((f.share_percent / maxFactorShare) * 100));
                    const [arahCls, arahText] = ARAH_BADGE[f.arah_dominan] || ARAH_BADGE.campuran;
                    return (
                      <div key={f.kode} className="stack" style={{ gap: 6, padding: '10px 0', borderBottom: '1px solid var(--border)' }}>
                        <div className="row" style={{ justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
                          <div style={{ flex: 1, minWidth: 0 }}>
                            <b>{f.label}</b>
                            <span className="muted" style={{ fontSize: 12, marginLeft: 8 }}>
                              {f.dapat_diubah_sekolah ? 'Dapat diintervensi sekolah' : 'Faktor konteks / capaian lalu'}
                            </span>
                          </div>
                          <div className="row" style={{ gap: 8, alignItems: 'center' }}>
                            <span className={`pill ${arahCls}`}>{arahText}</span>
                            <b style={{ minWidth: 48, textAlign: 'right', fontSize: 13 }}>{fmt(f.share_percent)}%</b>
                          </div>
                        </div>
                        <div style={{ height: 10, background: 'var(--soft)', borderRadius: 4, overflow: 'hidden' }}>
                          <div style={{ width: `${widthPct}%`, height: '100%', background: f.dapat_diubah_sekolah ? 'var(--primary)' : 'var(--muted)', borderRadius: 4 }} />
                        </div>
                        <p className="muted" style={{ fontSize: 12, margin: 0 }}>
                          Rata-rata pengaruh ±{fmt(f.avg_abs_impact)} poin · Menahan di {fmtInt(f.neg_schools)} sekolah · Menopang di {fmtInt(f.pos_schools)} sekolah.
                        </p>
                      </div>
                    );
                  })
                )}
              </div>
            )}

            {tab === 'praktik' && (
              <div className="stack" style={{ gap: 12 }}>
                <p className="muted" style={{ fontSize: 13 }}>
                  Sekolah nyata di cakupan <b>{d.scope_label}</b> yang diprediksi naik kategori atau mengalami peningkatan skor tertinggi, beserta faktor kekuatannya menurut model.
                </p>
                {d.best_practices.length === 0 ? (
                  <p className="muted">
                    Belum ada sekolah pada cakupan filter ini yang diprediksi mengalami peningkatan skor yang menonjol.
                  </p>
                ) : (
                  d.best_practices.map(bp => (
                    <div key={bp.school_id} className="card stack" style={{ gap: 10 }}>
                      <div className="row" style={{ justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
                        <div>
                          <b>{bp.school_name}</b>
                          <p className="muted" style={{ fontSize: 12.5, margin: '2px 0 0' }}>
                            {[bp.npsn ? `NPSN ${bp.npsn}` : null, bp.jenjang ? bp.jenjang.toUpperCase() : null, bp.province_name || bp.region].filter(Boolean).join(' · ')}
                          </p>
                        </div>
                        <div className="row" style={{ gap: 8, alignItems: 'center' }}>
                          <span className={`pill ${bp.upgraded ? 'ok' : 'md'}`}>{bp.upgrade_label}</span>
                          <Link className="btn sec sm" to={`/k-cari?school=${bp.school_id}`}>Lihat detail</Link>
                        </div>
                      </div>

                      <div className="row equal" style={{ gap: 12, fontSize: 13 }}>
                        <div className="grow1">
                          <span className="muted">Literasi ({bp.last_year} &rarr; {bp.target_year}):</span>{' '}
                          <b>{fmt(bp.lit_last)} &rarr; {fmt(bp.lit_predicted)}</b>{' '}
                          <span className="muted">({sign(bp.lit_delta)})</span>{' '}
                          <CategoryBadge value={bp.lit_predicted_category} />
                        </div>
                        <div className="grow1">
                          <span className="muted">Numerasi ({bp.last_year} &rarr; {bp.target_year}):</span>{' '}
                          <b>{fmt(bp.num_last)} &rarr; {fmt(bp.num_predicted)}</b>{' '}
                          <span className="muted">({sign(bp.num_delta)})</span>{' '}
                          <CategoryBadge value={bp.num_predicted_category} />
                        </div>
                      </div>

                      {bp.strengths?.length > 0 && (
                        <p className="muted" style={{ fontSize: 12.5, margin: 0 }}>
                          <b>Faktor penopang utama:</b> {bp.strengths.join(' · ')}
                        </p>
                      )}
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </>
      )}
    </AppShell>
  );
}
