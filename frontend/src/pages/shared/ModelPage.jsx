import { Fragment, useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import AppShell from '../../components/shell/AppShell.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import Icon from '../../components/Icon.jsx';
import { fmt } from '../../lib/format.js';
import { modelsApi } from '../../services/api.js';
import { MODEL_ORDER, sortModels } from '../../components/ui/ModelSelect.jsx';

const COLS = [
  ['gabungan', 'Gabungan'],
  ['num', 'Numerasi'],
  ['lit', 'Literasi'],
];

const METRICS = [
  ['smape', 'SMAPE (%)'],
  ['mae', 'MAE'],
  ['rmse', 'RMSE'],
];

const MODEL_META = {
  E_sel: {
    tag: 'E-sel',
    title: 'Fitur Terpilih',
    desc: '56 fitur teratas hasil seleksi termasuk skor Literasi dan Numerasi tahun sebelumnya.',
    recommended: true,
  },
  E_gabungan: {
    tag: 'Model E',
    title: 'Gabungan Lengkap',
    desc: 'Menggabungkan seluruh kelompok fitur identitas, sumber daya, sosial-ekonomi, iklim, dan akreditasi.',
  },
  D_sosek_agregat_iklim_akreditasi: {
    tag: 'Model D',
    title: 'Iklim, Akreditasi & SES Agregat',
    desc: 'Indikator iklim sekolah, akreditasi, dan sosial-ekonomi agregat disertai skor tahun lalu.',
  },
  C_sosek_siswa: {
    tag: 'Model C',
    title: 'Sosial-Ekonomi Siswa',
    desc: 'Agregat survei latar belakang siswa di tingkat sekolah disertai skor tahun lalu.',
  },
  B_sumberdaya_sekolah: {
    tag: 'Model B',
    title: 'Sumber Daya Sekolah',
    desc: 'Sumber daya sekolah seperti pendidik, ruang kelas, internet, dan fasilitas disertai skor tahun lalu.',
  },
  A_identitas_wilayah: {
    tag: 'Model A',
    title: 'Identitas & Wilayah',
    desc: 'Hanya menggunakan profil identitas sekolah, wilayah, dan skor tahun sebelumnya.',
  },
};

const WORKFLOW_STEPS = [
  {
    title: 'Riwayat skor utama',
    desc: 'Rata-rata skor Literasi (lit_lag1) dan Numerasi (num_lag1) tahun sebelumnya menjadi pijakan utama.',
  },
  {
    title: 'Fitur sesuai varian',
    desc: 'Fitur domain ditambahkan sesuai varian model (A–E); fitur numerik yang kosong diisi nilai median.',
  },
  {
    title: 'Inferensi FT-Transformer',
    desc: 'Model terlatih menghitung proyeksi skor 1 tahun ke depan tanpa perlu dilatih ulang saat unggah data.',
  },
  {
    title: 'Penjelasan faktor (SHAP)',
    desc: 'Kontribusi tiap indikator dihitung agar arah kenaikan atau penurunan mudah dipahami.',
  },
];

const METRIC_GLOSSARY = [
  {
    name: 'SMAPE (%)',
    desc: 'Selisih dalam persentase agar galat mudah dibandingkan antar target.',
  },
  {
    name: 'MAE',
    desc: 'Rata-rata selisih absolut antara hasil prediksi dan skor sebenarnya.',
  },
  {
    name: 'RMSE',
    desc: 'Mirip MAE, tetapi memberi bobot lebih besar pada selisih yang jauh.',
  },
  {
    name: 'Gabungan',
    desc: 'Nilai galat rata-rata gabungan untuk target Literasi dan Numerasi.',
  },
];

const LIMITATIONS = [
  'Riwayat data sekolah hanya dua atau tiga tahun sehingga pola tren belum cukup stabil.',
  'Terjadi perubahan besar di sekolah (misalnya lonjakan jumlah siswa atau perubahan kurikulum) yang belum tercatat di data.',
  'Skor Literasi atau Numerasi tahun-tahun sebelumnya berfluktuasi tajam.',
  'Banyak kolom fitur yang kosong sehingga model harus bergantung pada nilai pengisi median.',
];

/* Dipakai di #/s-model dan #/k-model (doc §2.4/§3.8: komponen ModelPage bersama). */
export default function ModelPage({ role }) {
  useEffect(() => { document.title = 'Tentang Model · EduCast'; }, []);

  const [state, setState] = useState({ models: null, loading: true, error: null });

  const load = useCallback(() => {
    setState(s => ({ models: s.models, loading: true, error: null }));
    modelsApi.list()
      .then(models => setState({ models: sortModels(models), loading: false, error: null }))
      .catch(e => setState({ models: null, loading: false, error: e.message }));
  }, []);

  useEffect(() => { load(); }, [load]);

  const isKemen = role === 'kemendikbud';
  const nav = isKemen ? 'k-model' : 's-model';
  const hasLit = state.models?.some(m => m.metrics?.lit);
  const cols = useMemo(() => COLS.filter(([k]) => k !== 'lit' || hasLit), [hasLit]);

  const bestMap = useMemo(() => {
    if (!state.models?.length) return {};
    const map = {};
    for (const [k] of cols) {
      for (const [mk] of METRICS) {
        const vals = state.models
          .map(m => m.metrics?.[k]?.[mk])
          .filter(v => v != null);
        map[`${k}:${mk}`] = vals.length ? Math.min(...vals) : null;
      }
    }
    return map;
  }, [state.models, cols]);

  const variantKeys = useMemo(() => {
    if (state.models?.length) return state.models.map(m => m.name);
    return MODEL_ORDER;
  }, [state.models]);

  return (
    <AppShell nav={nav}>
      {/* Header halaman */}
      <div className="page-h">
        <div>
          <h1>Tentang Model</h1>
          <p className="lead">
            Cara kerja forecasting Literasi (LIT) dan Numerasi (NUM) {isKemen ? 'sekolah' : 'sekolah Anda'},
            perbandingan akurasi tiap varian model, serta batas yang perlu {isKemen ? 'diketahui' : 'Anda ketahui'} sebelum memakainya.
          </p>
        </div>
        <div className="actions">
          <Link className="btn sec" to={isKemen ? '/k-data' : '/s-data'}>
            <Icon name="db" />
            {isKemen ? 'Data & Metodologi' : 'Data Sekolah'}
          </Link>
          <Link className="btn" to={isKemen ? '/k-forecast' : '/s-beranda'}>
            <Icon name="trend" />
            {isKemen ? 'Buka Forecast' : 'Ke Beranda untuk Forecast'}
          </Link>
        </div>
      </div>

      {/* Ringkasan spesifikasi model */}
      <div className="model-facts">
        <div className="model-fact">
          <span className="model-fact-k">Arsitektur</span>
          <span className="model-fact-v">FT-Transformer</span>
          <span className="model-fact-d">Model tabular terlatih; tidak dilatih ulang setiap unggah data.</span>
        </div>
        <div className="model-fact">
          <span className="model-fact-k">Varian tersedia</span>
          <span className="model-fact-v">{state.models?.length || MODEL_ORDER.length} Model</span>
          <span className="model-fact-d">Kelompok fitur domain A–E dan varian fitur terpilih (E-sel).</span>
        </div>
        <div className="model-fact">
          <span className="model-fact-k">Horizon &amp; target</span>
          <span className="model-fact-v">1 Tahun ke Depan</span>
          <span className="model-fact-d">Memprediksi rata-rata skor Literasi (LIT) dan Numerasi (NUM).</span>
        </div>
        <div className="model-fact">
          <span className="model-fact-k">Interpretabilitas</span>
          <span className="model-fact-v">SHAP &amp; Simulasi</span>
          <span className="model-fact-d">Menampilkan faktor pendorong dan uji perubahan skenario.</span>
        </div>
      </div>

      {/* Cara kerja */}
      <section className="card stack">
        <div className="stack" style={{ gap: 6 }}>
          <h2 className="card-t">Cara kerja model</h2>
          <p className="muted" style={{ fontSize: 14 }}>
            Model forecasting dilatih di luar aplikasi ini pada data Rapor Pendidikan lintas tahun.
            Prediksi dihitung dari rata-rata skor tahun sebelumnya (<code>lit_lag1</code> dan <code>num_lag1</code> sebagai fitur utama)
            ditambah fitur pendukung sesuai varian model yang dipilih.
          </p>
        </div>
        <div className="sim-flow">
          {WORKFLOW_STEPS.map((step, idx) => (
            <Fragment key={step.title}>
              <div className="sim-flow-step">
                <div className="sim-flow-step-head">
                  <span className="sim-flow-num">{idx + 1}</span>
                  <span>{step.title}</span>
                </div>
                <p>{step.desc}</p>
              </div>
              {idx < WORKFLOW_STEPS.length - 1 && (
                <div className="sim-flow-arrow" aria-hidden="true">&rarr;</div>
              )}
            </Fragment>
          ))}
        </div>
      </section>

      {/* Tabel evaluasi validasi (lebar penuh agar 10 kolom lega & rapi) */}
      <section className="card stack">
        <div className="row" style={{ justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
          <div className="stack" style={{ gap: 4 }}>
            <h2 className="card-t">Perbandingan akurasi model</h2>
            <p className="muted" style={{ fontSize: 13.5 }}>
              Nilai galat antar varian model pada data validasi. Semakin kecil angkanya, semakin dekat hasil forecast ke skor sebenarnya.
            </p>
          </div>
          {state.models?.length > 0 && (
            <span className="badge a">Nilai terkecil tiap kolom disorot</span>
          )}
        </div>

        {state.error ? (
          <ErrorState message={state.error} onRetry={load} />
        ) : state.loading && !state.models ? (
          <p className="muted" style={{ fontSize: 14 }}>
            <span className="spin" style={{ marginRight: 8 }} />
            Memuat data evaluasi model...
          </p>
        ) : !state.models?.length ? (
          <p className="muted" style={{ fontSize: 14 }}>Belum ada data evaluasi model yang tersedia.</p>
        ) : (
          <div className="tablewrap">
            <table className="model-eval-table">
              <thead>
                <tr>
                  <th rowSpan={2}>Model</th>
                  {cols.map(([k, label]) => (
                    <th key={k} colSpan={METRICS.length} className="grp">{label}</th>
                  ))}
                </tr>
                <tr>
                  {cols.map(([k]) => METRICS.map(([mk, ml], idx) => (
                    <th key={k + mk} className={`num${idx === 0 ? ' grp-start' : ''}`}>{ml}</th>
                  )))}
                </tr>
              </thead>
              <tbody>
                {state.models.map(m => {
                  const meta = MODEL_META[m.name];
                  return (
                    <tr key={m.id}>
                      <td className="model-name-cell">
                        <span className="model-title">
                          {meta ? `${meta.tag} · ${meta.title}` : m.name}
                        </span>
                        <code className="model-code">{m.name}</code>
                      </td>
                      {cols.map(([k]) => METRICS.map(([mk], idx) => {
                        const v = m.metrics?.[k]?.[mk];
                        const best = bestMap[`${k}:${mk}`];
                        const isBest = v != null && best != null && v === best;
                        return (
                          <td key={k + mk} className={`num${idx === 0 ? ' grp-start' : ''}`}>
                            {v == null ? (
                              <span className="muted">-</span>
                            ) : isBest ? (
                              <span className="best-val">{fmt(v, 2)}</span>
                            ) : (
                              fmt(v, 2)
                            )}
                          </td>
                        );
                      }))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Arti metrik */}
        <div className="stack" style={{ gap: 8 }}>
          <h3 style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--text-2)' }}>Arti metrik evaluasi</h3>
          <div className="metric-glossary">
            {METRIC_GLOSSARY.map(item => (
              <div key={item.name} className="metric-item">
                <b>{item.name}</b>
                <p>{item.desc}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="callout">
          <Icon name="info" />
          <div>
            Angka yang ditebalkan dan disorot menandakan galat terkecil (terbaik) pada kolom tersebut.
            Literasi umumnya lebih sulit diprediksi dibandingkan numerasi. Gunakan hasil forecast sebagai gambaran arah naik atau turun, bukan angka pasti.
          </div>
        </div>
      </section>

      {/* Penjelasan 6 varian model */}
      <section className="card stack">
        <div className="stack" style={{ gap: 4 }}>
          <h2 className="card-t">Mengenal varian model (A–E)</h2>
          <p className="muted" style={{ fontSize: 13.5 }}>
            Setiap varian menggunakan kombinasi kelompok fitur yang berbeda dan dapat dipilih sebelum menjalankan forecast.
          </p>
        </div>
        <div className="model-variants">
          {variantKeys.map(key => {
            const meta = MODEL_META[key];
            return (
              <div key={key} className="model-variant">
                <div className="model-variant-head">
                  <span className="model-variant-title">
                    {meta ? `${meta.tag}: ${meta.title}` : key}
                  </span>
                  {meta?.recommended && <span className="badge a">Bawaan</span>}
                </div>
                <code>{key}</code>
                <p>{meta?.desc || 'Varian model forecasting skor Literasi dan Numerasi.'}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Bawah: dua kartu seimbang */}
      <div className="row equal">
        <section className="card grow1 stack">
          <h2 className="card-t">Kapan hasil kurang dapat diandalkan</h2>
          <ul className="model-limits">
            {LIMITATIONS.map(item => (
              <li key={item}>
                <Icon name="alert" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </section>

        <section className="card grow1 stack">
          <h2 className="card-t">Ringkasan penggunaan</h2>
          <ul className="checks">
            <li>
              <Icon name="check" className="y" />
              <span>{isKemen ? 'Mendukung forecast per sekolah terpilih maupun agregat satu Indonesia.' : 'Satu akun terhubung dengan satu sekolah.'}</span>
            </li>
            <li>
              <Icon name="check" className="y" />
              <span>Memproyeksikan skor Literasi dan Numerasi untuk 1 tahun ke depan.</span>
            </li>
            <li>
              <Icon name="check" className="y" />
              <span>Hasil ditampilkan sebagai kisaran disertai penjelasan faktor (SHAP), bukan angka kepastian.</span>
            </li>
            <li>
              <Icon name="check" className="y" />
              <span>Pilihan varian model dapat disesuaikan kapan saja pada halaman Forecast.</span>
            </li>
          </ul>
          <Link className="btn w" to={isKemen ? '/k-forecast' : '/s-beranda'}>
            {isKemen ? 'Mulai Forecast Sekarang' : 'Ke Beranda untuk Forecast'}
          </Link>
        </section>
      </div>
    </AppShell>
  );
}
