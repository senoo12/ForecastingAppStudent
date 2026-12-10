import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import AppShell from '../../components/shell/AppShell.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import { fmt } from '../../lib/format.js';
import { modelsApi } from '../../services/api.js';
import { sortModels } from '../../components/ui/ModelSelect.jsx';

const COLS = [['gabungan', 'Gabungan'], ['num', 'Numerasi'], ['lit', 'Literasi']];
const METRICS = [['smape', 'SMAPE (%)'], ['mae', 'MAE'], ['rmse', 'RMSE']];

function bestPerColumn(models, target, metric) {
  const vals = models.map(m => m.metrics?.[target]?.[metric]).filter(v => v != null);
  return vals.length ? Math.min(...vals) : null;
}

/* Dipakai di #/s-model dan #/k-model (doc §2.4/§3.8: komponen ModelPage bersama). */
export default function ModelPage({ role }) {
  useEffect(() => { document.title = 'Tentang Model · EduCast'; }, []);
  const [state, setState] = useState({ models: null, error: null });
  useEffect(() => { modelsApi.list().then(models => setState({ models: sortModels(models), error: null })).catch(e => setState({ models: null, error: e.message })); }, []);

  const hasLit = state.models?.some(m => m.metrics?.lit);
  const cols = COLS.filter(([k]) => k !== 'lit' || hasLit);
  const nav = role === 'kemendikbud' ? 'k-model' : 's-model';

  return (
    <AppShell nav={nav}>
      <h1>Tentang Model</h1>
      <p className="lead">Cara kerja forecasting literasi (LIT) dan numerasi (NUM) {role === 'kemendikbud' ? 'sekolah' : 'sekolah Anda'} dan batas yang perlu {role === 'kemendikbud' ? 'diketahui' : 'Anda ketahui'} sebelum memakainya.</p>

      <div className="row">
        <div className="grow2 stack">
          <div className="card stack">
            <h3 className="card-t">Cara kerja</h3>
            <p>
              Model forecasting (FT-Transformer) dilatih di luar aplikasi ini dan tidak dilatih ulang setiap kali Anda mengunggah data.
              Prediksi dihitung dari rata-rata skor LIT dan NUM tahun-tahun sebelumnya (<code>lit_lag1</code>, <code>num_lag1</code> sebagai fitur utama)
              ditambah fitur lain sesuai varian model (A–E); fitur yang tidak tersedia diisi dengan nilai median.
            </p>
          </div>
          <div className="card stack">
            <h3 className="card-t">Seberapa akurat?</h3>
            <p className="muted" style={{ fontSize: 13 }}>Tabel membandingkan galat antar model pada data validasi. Angka yang lebih kecil berarti forecast lebih dekat ke skor yang sebenarnya.</p>
            {state.error ? <ErrorState message={state.error} /> : !state.models ? null : (
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr><th rowSpan={2}>Model</th>{cols.map(([k, label]) => <th key={k} colSpan={3}>{label}</th>)}</tr>
                    <tr>{cols.map(([k]) => METRICS.map(([mk, ml]) => <th key={k + mk}>{ml}</th>))}</tr>
                  </thead>
                  <tbody>
                    {state.models.map(m => (
                      <tr key={m.id}>
                        <td>{m.name}</td>
                        {cols.map(([k]) => METRICS.map(([mk]) => {
                          const v = m.metrics?.[k]?.[mk];
                          const best = bestPerColumn(state.models, k, mk);
                          return <td key={k + mk} style={{ fontWeight: v != null && v === best ? 700 : 400 }}>{v != null ? fmt(v, 2) : '-'}</td>;
                        }))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <h4>Arti angka-angkanya</h4>
            <ul className="bullets">
              <li><b>MAE</b>: rata-rata selisih absolut antara prediksi dan skor sebenarnya.</li>
              <li><b>RMSE</b>: mirip MAE, tetapi memberi bobot lebih pada selisih yang besar.</li>
              <li><b>SMAPE</b>: selisih dalam persentase, memudahkan perbandingan antar target.</li>
              <li><b>Gabungan</b>: galat gabungan literasi dan numerasi.</li>
            </ul>
            <p className="muted" style={{ fontSize: 13 }}>Angka tebal adalah nilai terkecil (terbaik) pada kolom tersebut. Literasi umumnya lebih sulit diprediksi daripada numerasi. Gunakan hasil forecast sebagai gambaran arah naik atau turun, bukan angka pasti.</p>
          </div>
          <div className="card stack">
            <h3 className="card-t">Kapan hasil kurang bisa diandalkan</h3>
            <ul className="bullets">
              <li>Data sekolah hanya dua atau tiga tahun, sehingga tren belum stabil.</li>
              <li>Ada perubahan besar di sekolah (misalnya perubahan jumlah siswa atau kurikulum) yang tidak tercatat di data.</li>
              <li>Nilai LIT atau NUM tahun-tahun sebelumnya naik turun tajam.</li>
            </ul>
          </div>
        </div>
        <div className="grow1 stack">
          <div className="card stack">
            <h3 className="card-t">Ringkas</h3>
            <ul className="bullets">
              <li>{role === 'kemendikbud' ? 'Forecast per sekolah atau satu Indonesia.' : 'Satu akun untuk satu sekolah.'}</li>
              <li>Forecasting 1 tahun ke depan.</li>
              <li>Ditampilkan sebagai kisaran, bukan kepastian.</li>
            </ul>
            <Link className="btn w" to={role === 'kemendikbud' ? '/k-forecast' : '/s-beranda'}>{role === 'kemendikbud' ? 'Ke Forecast' : 'Ke Beranda untuk Forecast'}</Link>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
