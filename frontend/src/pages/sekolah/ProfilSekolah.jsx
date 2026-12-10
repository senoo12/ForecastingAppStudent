import { useEffect, useState } from 'react';
import AppShell from '../../components/shell/AppShell.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import { useAuth } from '../../lib/auth.js';
import { schoolsApi } from '../../services/api.js';

export default function ProfilSekolah() {
  useEffect(() => { document.title = 'Profil · EduCast'; }, []);
  const { user } = useAuth();
  const [state, setState] = useState({ data: null, loading: true, error: null });

  useEffect(() => { schoolsApi.me().then(data => setState({ data, loading: false, error: null })).catch(e => setState({ data: null, loading: false, error: e.message })); }, []);

  return (
    <AppShell nav="s-profil">
      <h1>Profil</h1>
      <p className="lead">Data sekolah dan akun Anda.</p>
      {state.error ? <ErrorState message={state.error} /> : !state.data ? null : (
        <div className="card stack" style={{ maxWidth: 480 }}>
          <Row label="Nama sekolah" value={state.data.name} />
          <Row label="NPSN" value={state.data.npsn} />
          <Row label="Jenjang" value={state.data.jenjang || '-'} />
          <Row label="Status" value={state.data.status || '-'} />
          <Row label="Provinsi" value={state.data.province?.name || '-'} />
          <Row label="Wilayah" value={state.data.region || '-'} />
          <Row label="Email akun" value={user?.email} />
        </div>
      )}
    </AppShell>
  );
}

function Row({ label, value }) {
  return <div><div className="muted" style={{ fontSize: 13 }}>{label}</div><div style={{ fontWeight: 600 }}>{value}</div></div>;
}
