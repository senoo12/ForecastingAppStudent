import { useEffect, useState } from 'react';
import AppShell from '../../components/shell/AppShell.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import { metaApi } from '../../services/api.js';

const TITLES = { wajib: 'Kolom wajib & target', a: 'Domain A – Profil sekolah & wilayah', b: 'Domain B – Sumber daya & fasilitas', c: 'Domain C – Latar belakang siswa (bg*)', d: 'Domain D – Indikator asesmen & SES', lain: 'Kolom lain & dikecualikan' };

export default function DataMetodologi() {
  useEffect(() => { document.title = 'Data & Metodologi · EduCast'; }, []);
  const [state, setState] = useState({ data: null, error: null });
  useEffect(() => { metaApi.dataFormat().then(data => setState({ data, error: null })).catch(e => setState({ data: null, error: e.message })); }, []);

  return (
    <AppShell nav="k-data">
      <h1>Data &amp; Metodologi</h1>
      <p className="lead">Sumber data dan cara prediksi dibuat.</p>

      <div className="row">
        <div className="card grow1 stack">
          <h3 className="card-t">Sumber data</h3>
          <ul className="bullets"><li>Rapor Pendidikan</li><li>Asesmen Nasional</li><li>Dapodik</li></ul>
        </div>
        <div className="card grow1 stack">
          <h3 className="card-t">Metodologi</h3>
          <p>Model FT-Transformer dilatih pada data Rapor Pendidikan lintas tahun untuk memprediksi skor satu tahun ke depan, dengan evaluasi memakai SMAPE, MAE, dan RMSE.</p>
        </div>
      </div>

      <div className="stack" style={{ gap: 4 }}>
        <h2 style={{ fontSize: 20, fontWeight: 700 }}>Domain kolom data</h2>
        <p className="lead">Kategori kolom yang dipakai sebagai fitur model forecasting.</p>
      </div>
      {state.error ? <ErrorState message={state.error} /> : (
        <div className="row equal">
          {(state.data?.domains || []).map(d => (
            <section key={d.key} className="card stack grow1" style={{ gap: 10 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                <div className="card-t">{TITLES[d.key] || d.title}</div>
                <span className="pill act">{d.columns.length} kolom</span>
              </div>
              <div className="tags" style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                {d.columns.map(c => <code key={c}>{c}</code>)}
              </div>
            </section>
          ))}
        </div>
      )}
    </AppShell>
  );
}
