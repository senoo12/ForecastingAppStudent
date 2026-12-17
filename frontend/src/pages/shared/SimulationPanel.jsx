import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import CategoryBadge from '../../components/ui/CategoryBadge.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import Icon from '../../components/Icon.jsx';
import { fmt, sign } from '../../lib/format.js';
import { TARGET_LABEL } from '../../lib/category.js';
import { forecastApi } from '../../services/api.js';

const DEFAULT_VISIBLE = 8;

const SIM_FLOW_STEPS = [
  {
    title: 'Salin data sekolah',
    desc: 'Semua data awal sekolah dipakai sebagai titik mulai (data asli tidak ikut berubah).',
  },
  {
    title: 'Ganti indikator',
    desc: 'Hanya angka yang Anda ubah yang diganti; indikator lainnya dibiarkan tetap sama.',
  },
  {
    title: 'Hitung ulang prediksi',
    desc: 'Data hasil ubahan dihitung ulang oleh model untuk memperkirakan skor baru.',
  },
  {
    title: 'Bandingkan selisih',
    desc: 'Skor baru dikurangi prediksi awal. Lebih tinggi tampil hijau (+), lebih rendah tampil merah (-).',
  },
];

function decimalsFor(step) {
  if (!step || step >= 1) return 0;
  if (step < 0.1) return 2;
  return 1;
}

function fmtFeatureVal(feature, val) {
  if (val == null || val === '') return '-';
  if (feature.kind === 'categorical') return String(val);
  return fmt(val, decimalsFor(feature.step));
}

function isModified(feature, overrides) {
  if (!(feature.feature in overrides)) return false;
  const v = overrides[feature.feature];
  if (feature.kind === 'categorical') return String(v) !== String(feature.current);
  return Math.abs(Number(v) - Number(feature.current)) > 1e-6;
}

function diffPillClass(delta) {
  if (delta > 0.05) return 'ok';
  if (delta < -0.05) return 'hi';
  return 'md';
}

export default function SimulationPanel({ runId, result }) {
  const [opts, setOpts] = useState({ data: null, loading: true, error: null });
  const [overrides, setOverrides] = useState({});
  const [sim, setSim] = useState({ data: null, loading: false, error: null });
  const [themeFilter, setThemeFilter] = useState('all');
  const [showAll, setShowAll] = useState(false);
  const [onlyChanged, setOnlyChanged] = useState(false);
  const reqSeq = useRef(0);

  const optSeq = useRef(0);

  const loadOptions = useCallback(() => {
    const seq = ++optSeq.current;
    setOpts({ data: null, loading: true, error: null });
    setOverrides({});
    setSim({ data: null, loading: false, error: null });
    setThemeFilter('all');
    setShowAll(false);
    setOnlyChanged(false);
    forecastApi.simulationOptions(runId, result.id)
      .then(data => {
        if (optSeq.current === seq) setOpts({ data, loading: false, error: null });
      })
      .catch(e => {
        if (optSeq.current === seq) setOpts({ data: null, loading: false, error: e.message });
      });
  }, [runId, result.id]);

  useEffect(() => { loadOptions(); }, [loadOptions]);

  // Hitung jumlah perubahan efektif terhadap nilai awal
  const activeOverrides = useMemo(() => {
    if (!opts.data?.features) return {};
    const out = {};
    for (const f of opts.data.features) {
      if (isModified(f, overrides)) out[f.feature] = overrides[f.feature];
    }
    return out;
  }, [opts.data, overrides]);

  const changedCount = Object.keys(activeOverrides).length;

  // Jalankan simulasi otomatis (debounced) setiap kali nilai indikator berubah
  useEffect(() => {
    if (!opts.data?.supported) return;
    if (changedCount === 0) {
      reqSeq.current += 1;
      setSim({ data: null, loading: false, error: null });
      return;
    }
    const seq = ++reqSeq.current;
    setSim(s => ({ ...s, loading: true, error: null }));
    const timer = setTimeout(() => {
      forecastApi.simulate(runId, result.id, activeOverrides)
        .then(data => {
          if (reqSeq.current === seq) setSim({ data, loading: false, error: null });
        })
        .catch(e => {
          if (reqSeq.current === seq) setSim(s => ({ data: s.data, loading: false, error: e.message }));
        });
    }, 280);
    return () => clearTimeout(timer);
  }, [runId, result.id, opts.data?.supported, changedCount, activeOverrides]);

  const themes = useMemo(() => {
    if (!opts.data?.features) return [];
    const map = new Map();
    for (const f of opts.data.features) {
      if (!map.has(f.tema)) map.set(f.tema, f.tema_label || f.tema);
    }
    return Array.from(map.entries());
  }, [opts.data]);

  const visibleFeatures = useMemo(() => {
    const all = opts.data?.features || [];
    let list = all;
    if (themeFilter !== 'all') list = list.filter(f => f.tema === themeFilter);
    if (onlyChanged) list = list.filter(f => f.feature in activeOverrides);
    if (!showAll && themeFilter === 'all' && !onlyChanged && list.length > DEFAULT_VISIBLE) {
      return list.slice(0, DEFAULT_VISIBLE);
    }
    return list;
  }, [opts.data, themeFilter, onlyChanged, showAll, activeOverrides]);

  const setFeatureValue = (feature, rawVal) => {
    if (feature.kind === 'numeric' && (rawVal === '' || rawVal == null)) return;
    setOverrides(prev => {
      const next = { ...prev };
      if (feature.kind === 'numeric') {
        const num = Number(rawVal);
        if (!Number.isFinite(num)) return prev;
        const clamped = Math.min(feature.max, Math.max(feature.min, num));
        if (Math.abs(clamped - Number(feature.current)) <= 1e-6) {
          delete next[feature.feature];
        } else {
          next[feature.feature] = clamped;
        }
      } else {
        if (String(rawVal) === String(feature.current)) {
          delete next[feature.feature];
        } else {
          next[feature.feature] = String(rawVal);
        }
      }
      return next;
    });
  };

  const resetFeature = featureName => {
    setOverrides(prev => {
      const next = { ...prev };
      delete next[featureName];
      return next;
    });
  };

  const applyPreset = preset => {
    setOverrides({ ...preset.overrides });
    setThemeFilter('all');
    setOnlyChanged(false);
  };

  const resetAll = () => {
    setOverrides({});
    setOnlyChanged(false);
  };

  if (opts.loading) {
    return <p className="muted"><span className="spin" style={{ marginRight: 8 }} />Menyiapkan indikator simulasi...</p>;
  }
  if (opts.error) {
    return <ErrorState message={opts.error} onRetry={loadOptions} />;
  }
  if (!opts.data) return null;

  const data = opts.data;
  if (!data.supported) {
    return (
      <div className="callout">
        <span className="ico"><Icon name="info" /></span>
        <div>
          <b>Simulasi skenario tidak tersedia untuk {data.model_name}</b>
          <p style={{ marginTop: 4 }}>{data.unsupported_reason}</p>
        </div>
      </div>
    );
  }

  const baseline = sim.data?.baseline || data.baseline;
  const simulated = sim.data?.simulated || data.baseline;
  const diff = sim.data?.diff || { lit: 0, num: 0, lit_category_changed: false, num_category_changed: false };
  const totalFilteredCount = (data.features || []).filter(f =>
    (themeFilter === 'all' || f.tema === themeFilter) && (!onlyChanged || f.feature in activeOverrides)
  ).length;

  return (
    <div className="stack">
      <div className="callout">
        <span className="ico"><Icon name="info" /></span>
        <div>
          Ubah satu atau beberapa indikator yang dapat diintervensi sekolah untuk melihat perkiraan perubahan prediksi{' '}
          <b>{result.target_year}</b> dari <b>{data.model_name}</b>. Perubahan ini bersifat simulasi dan tidak mengubah data tersimpan.
          {' '}Batas angka pada tiap penggeser menyesuaikan kisaran nyata sebagian besar sekolah di Indonesia (tidak selalu 0–100) agar skenario yang dicoba tetap realistis.
        </div>
      </div>

      {/* Alur cara menghitung simulasi */}
      <div className="card stack" style={{ gap: 10 }}>
        <div>
          <b>Alur cara menghitung simulasi</b>
          <p className="muted" style={{ fontSize: 12.5 }}>
            Setiap kali indikator digeser, sistem menghitung ulang prediksi skor melalui 4 langkah berikut:
          </p>
        </div>
        <div className="sim-flow" role="list" aria-label="Alur cara menghitung simulasi">
          {SIM_FLOW_STEPS.map((step, idx) => (
            <Fragment key={step.title}>
              <div className="sim-flow-step" role="listitem">
                <div className="sim-flow-step-head">
                  <span className="sim-flow-num">{idx + 1}</span>
                  <span>{step.title}</span>
                </div>
                <p>{step.desc}</p>
              </div>
              {idx < SIM_FLOW_STEPS.length - 1 && (
                <span className="sim-flow-arrow" aria-hidden="true">&rarr;</span>
              )}
            </Fragment>
          ))}
        </div>
      </div>

      {/* Kartu perbandingan prediksi awal vs hasil skenario */}
      <div className="row equal">
        {['lit', 'num'].map(t => {
          const baseT = baseline[t];
          const simT = simulated[t];
          const dVal = diff[t];
          const catChanged = diff[`${t}_category_changed`];
          return (
            <div key={t} className="card grow1 sim-compare">
              <div className="sim-compare-head">
                <h3 className="card-t">{TARGET_LABEL[t]} {result.target_year}</h3>
                {sim.loading ? (
                  <span className="muted" style={{ fontSize: 12 }}><span className="spin" style={{ marginRight: 6 }} />Menghitung...</span>
                ) : changedCount > 0 ? (
                  <span className={`pill ${diffPillClass(dVal)}`}>{sign(dVal)} poin</span>
                ) : (
                  <span className="muted" style={{ fontSize: 12 }}>Belum ada perubahan</span>
                )}
              </div>
              <div className="sim-compare-body">
                <div>
                  <div className="muted" style={{ fontSize: 12 }}>Prediksi awal</div>
                  <div className="sim-score">{fmt(baseT.predicted)}</div>
                  <CategoryBadge value={baseT.category} />
                </div>
                <div className="sim-arrow" aria-hidden="true">&rarr;</div>
                <div>
                  <div className="muted" style={{ fontSize: 12 }}>Hasil skenario</div>
                  <div className="sim-score sim-score-after">{fmt(simT.predicted)}</div>
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                    <CategoryBadge value={simT.category} />
                    {catChanged && <span className="pill act">Kategori berubah</span>}
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {sim.error && (
        <div className="alert warn">
          <span className="ico"><Icon name="alert" /></span>
          <div className="b">{sim.error}</div>
        </div>
      )}

      {/* Skenario cepat (presets) + reset */}
      <div className="card stack" style={{ gap: 12 }}>
        <div className="row" style={{ justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
          <div>
            <b>Skenario cepat</b>
            <p className="muted" style={{ fontSize: 12.5 }}>Terapkan kombinasi target indikator sekaligus untuk melihat efek gabungan.</p>
          </div>
          <button type="button" className="btn sec sm" disabled={changedCount === 0} onClick={resetAll}>
            Reset semua ({changedCount})
          </button>
        </div>
        {data.presets?.length > 0 ? (
          <div className="actions">
            {data.presets.map(p => (
              <button
                key={p.id}
                type="button"
                className="btn sec sm"
                title={p.description}
                onClick={() => applyPreset(p)}
              >
                {p.label}
              </button>
            ))}
          </div>
        ) : (
          <p className="muted" style={{ fontSize: 13 }}>Semua indikator utama sudah berada di atas kuartil atas nasional. Anda tetap dapat menggeser indikator di bawah secara manual.</p>
        )}
      </div>

      {/* Filter tema & daftar kontrol indikator */}
      <div className="stack" style={{ gap: 12 }}>
        <div className="row" style={{ justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
          <div className="sim-chips">
            <button type="button" className={`sim-chip ${themeFilter === 'all' ? 'on' : ''}`} onClick={() => setThemeFilter('all')}>
              Semua tema ({data.features.length})
            </button>
            {themes.map(([key, label]) => (
              <button key={key} type="button" className={`sim-chip ${themeFilter === key ? 'on' : ''}`} onClick={() => setThemeFilter(key)}>
                {label}
              </button>
            ))}
          </div>
          {changedCount > 0 && (
            <button type="button" className={`sim-chip ${onlyChanged ? 'on' : ''}`} onClick={() => setOnlyChanged(v => !v)}>
              Hanya yang diubah ({changedCount})
            </button>
          )}
        </div>

        <div className="sim-grid">
          {visibleFeatures.map(f => {
            const modified = f.feature in activeOverrides;
            const value = modified ? activeOverrides[f.feature] : f.current;
            const dragging = Math.min(f.shap_lit, f.shap_num) < -0.05;
            const canLiftToMedian = f.kind === 'numeric' && f.arah === 'naik' && Number(value) < Number(f.median) - 1e-6;
            const dec = decimalsFor(f.step);

            return (
              <div key={f.feature} className={`sim-item ${modified ? 'changed' : ''}`}>
                <div className="sim-item-head">
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <b>{f.label}</b>
                    <p className="muted" style={{ fontSize: 12, marginTop: 2 }}>{f.arti}</p>
                  </div>
                  <div className="sim-badges">
                    {dragging && <span className="pill or">Menahan skor</span>}
                    {modified && <span className="pill act">Diubah</span>}
                  </div>
                </div>

                {f.kind === 'numeric' ? (
                  <div className="stack" style={{ gap: 8 }}>
                    <div className="sim-control-row">
                      <input
                        type="range"
                        className="sim-range"
                        min={f.min}
                        max={f.max}
                        step={f.step}
                        value={Number(value)}
                        aria-label={f.label}
                        onChange={e => setFeatureValue(f, e.target.value)}
                      />
                      <input
                        type="number"
                        className="sim-num-input"
                        min={f.min}
                        max={f.max}
                        step={f.step}
                        value={Number(Number(value).toFixed(dec))}
                        aria-label={`Nilai ${f.label}`}
                        onChange={e => setFeatureValue(f, e.target.value)}
                      />
                    </div>
                    <div className="sim-meta">
                      <span>
                        Awal: <b>{fmtFeatureVal(f, f.current)}</b>
                        {f.is_imputed ? ' (nilai tengah)' : ''}
                        {' · '}Nilai tengah nasional: <b>{fmtFeatureVal(f, f.median)}</b>
                      </span>
                      <span className="sim-meta-actions">
                        {canLiftToMedian && (
                          <button type="button" className="sim-link" onClick={() => setFeatureValue(f, f.median)}>
                            Ke nilai tengah
                          </button>
                        )}
                        {modified && (
                          <button type="button" className="sim-link" onClick={() => resetFeature(f.feature)}>
                            Reset
                          </button>
                        )}
                      </span>
                    </div>
                    <div className="sim-range-note">
                      <span>
                        Batas simulasi: <b>{fmtFeatureVal(f, f.min)}–{fmtFeatureVal(f, f.max)}</b>
                        {f.data_min != null && f.data_max != null && (
                          Math.abs(Number(f.data_min) - Number(f.min)) > 1e-6 ||
                          Math.abs(Number(f.data_max) - Number(f.max)) > 1e-6
                        ) && (
                          <> · Kisaran seluruh Indonesia: <b>{fmtFeatureVal(f, f.data_min)}–{fmtFeatureVal(f, f.data_max)}</b></>
                        )}
                      </span>
                      <span>
                        {f.range_note || f.max_note || 'Batas ini mengikuti kisaran yang umum dicapai sebagian besar sekolah di Indonesia (tidak selalu 0–100) agar simulasi tetap realistis.'}
                      </span>
                    </div>
                  </div>
                ) : (
                  <div className="stack" style={{ gap: 8 }}>
                    <select
                      value={String(value)}
                      aria-label={f.label}
                      onChange={e => setFeatureValue(f, e.target.value)}
                    >
                      {f.options.map(opt => (
                        <option key={opt} value={opt}>{opt}</option>
                      ))}
                    </select>
                    <div className="sim-meta">
                      <span>Awal: <b>{fmtFeatureVal(f, f.current)}</b>{f.is_imputed ? ' (bawaan)' : ''}</span>
                      {modified && (
                        <button type="button" className="sim-link" onClick={() => resetFeature(f.feature)}>
                          Reset
                        </button>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {themeFilter === 'all' && !onlyChanged && totalFilteredCount > DEFAULT_VISIBLE && (
          <div>
            <button type="button" className="btn sec sm" onClick={() => setShowAll(v => !v)}>
              {showAll ? `Tampilkan ${DEFAULT_VISIBLE} indikator teratas saja` : `Tampilkan semua ${totalFilteredCount} indikator`}
            </button>
          </div>
        )}
      </div>

      {/* Ringkasan perubahan yang diterapkan */}
      {sim.data?.applied_changes?.length > 0 && (
        <div className="card stack" style={{ gap: 10 }}>
          <b>Ringkasan perubahan skenario ({sim.data.applied_changes.length} indikator)</b>
          <div className="tablewrap">
            <table>
              <thead>
                <tr>
                  <th>Indikator</th>
                  <th>Nilai awal</th>
                  <th>Nilai skenario</th>
                </tr>
              </thead>
              <tbody>
                {sim.data.applied_changes.map(ch => {
                  const feat = data.features.find(f => f.feature === ch.feature);
                  return (
                    <tr key={ch.feature}>
                      <td>{ch.label}</td>
                      <td>{feat ? fmtFeatureVal(feat, ch.before) : String(ch.before ?? '-')}</td>
                      <td><b>{feat ? fmtFeatureVal(feat, ch.after) : String(ch.after)}</b></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {data.catatan && <p className="muted" style={{ fontSize: 12 }}>{data.catatan}</p>}
    </div>
  );
}
