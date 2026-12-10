import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import AuthHero from '../components/auth/AuthHero.jsx';
import { authApi } from '../services/api.js';
import { toast } from '../lib/toast.js';

const ROLES = [['sekolah', 'Sekolah'], ['kemendikbud', 'Kemendikbud']];
const UNITS = ['Pusat Asesmen Pendidikan', 'Direktorat Jenderal PAUD Dikdasmen', 'Dinas Pendidikan Provinsi', 'Dinas Pendidikan Kabupaten/Kota', 'Lainnya'];

export default function RegisterPage() {
  const navigate = useNavigate();
  const [role, setRole] = useState('sekolah');
  const [name, setName] = useState('');
  const [npsn, setNpsn] = useState('');
  const [unit, setUnit] = useState(UNITS[0]);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [err, setErr] = useState({});
  const [busy, setBusy] = useState(false);

  useEffect(() => { document.title = 'Daftar · EduCast'; }, []);

  const validate = () => {
    const e = {};
    if (name.trim().length < 3) e.name = role === 'sekolah' ? 'Nama sekolah minimal 3 karakter.' : 'Nama lengkap minimal 3 karakter.';
    if (role === 'sekolah' && !/^\d{8}$/.test(npsn.trim())) e.npsn = 'NPSN harus 8 digit angka.';
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) e.email = 'Format email belum benar.';
    if (password.length < 8) e.password = 'Kata sandi minimal 8 karakter.';
    if (confirm !== password) e.confirm = 'Konfirmasi kata sandi tidak sama.';
    return e;
  };

  const submit = async e => {
    e.preventDefault();
    const v = validate();
    setErr(v);
    if (Object.keys(v).length) return;

    const body = role === 'sekolah'
      ? { role, name: name.trim(), npsn: npsn.trim(), email: email.trim(), password, password_confirmation: confirm }
      : { role, name: name.trim(), unit, email: email.trim(), password, password_confirmation: confirm };

    setBusy(true);
    try {
      await authApi.register(body);
      toast('Akun dibuat.', 'success');
      navigate(`/login?role=${role}&email=${encodeURIComponent(email.trim())}`, { replace: true });
    } catch (e) {
      if (e.details?.field) setErr({ [e.details.field]: e.message });
      else setErr({ form: e.message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="auth">
      <AuthHero />
      <section className="auth-form">
        <form onSubmit={submit} noValidate>
          <div className="stack" style={{ gap: 8 }}>
            <h2 style={{ fontSize: 28, fontWeight: 800 }}>Daftar</h2>
            <p className="muted">Buat akun baru sesuai peran Anda.</p>
          </div>

          <div className="field">
            <label>Peran</label>
            <div className="seg">
              {ROLES.map(([key, label]) => (
                <button key={key} type="button" className={role === key ? 'on' : ''} onClick={() => setRole(key)}>{label}</button>
              ))}
            </div>
          </div>

          {err.form && <p className="err" role="alert">{err.form}</p>}

          <div className="field">
            <label htmlFor="name">{role === 'sekolah' ? 'Nama sekolah' : 'Nama lengkap'}</label>
            <input id="name" placeholder={role === 'sekolah' ? 'Contoh: SMA Negeri 1' : 'Nama lengkap'} value={name} onChange={e => setName(e.target.value)} aria-invalid={!!err.name} />
            <span className="err" role="alert">{err.name}</span>
          </div>

          {role === 'sekolah' ? (
            <div className="field">
              <label htmlFor="npsn">Kode sekolah (NPSN)</label>
              <input id="npsn" placeholder="8 digit angka" value={npsn} onChange={e => setNpsn(e.target.value)} aria-invalid={!!err.npsn} />
              <span className="err" role="alert">{err.npsn}</span>
            </div>
          ) : (
            <div className="field">
              <label htmlFor="unit">Unit kerja</label>
              <select id="unit" value={unit} onChange={e => setUnit(e.target.value)}>
                {UNITS.map(u => <option key={u}>{u}</option>)}
              </select>
            </div>
          )}

          <div className="field">
            <label htmlFor="email">Email</label>
            <input id="email" type="email" autoComplete="username" value={email} onChange={e => setEmail(e.target.value)} aria-invalid={!!err.email} />
            <span className="err" role="alert">{err.email}</span>
          </div>
          <div className="field">
            <label htmlFor="password">Kata sandi</label>
            <input id="password" type="password" autoComplete="new-password" placeholder="Minimal 8 karakter" value={password} onChange={e => setPassword(e.target.value)} aria-invalid={!!err.password} />
            <span className="err" role="alert">{err.password}</span>
          </div>
          <div className="field">
            <label htmlFor="confirm">Konfirmasi kata sandi</label>
            <input id="confirm" type="password" autoComplete="new-password" placeholder="Ulangi kata sandi" value={confirm} onChange={e => setConfirm(e.target.value)} aria-invalid={!!err.confirm} />
            <span className="err" role="alert">{err.confirm}</span>
          </div>

          <button className="btn lg" type="submit" disabled={busy}>{role === 'sekolah' ? 'Daftar sebagai Sekolah' : 'Daftar sebagai Kemendikbud'}</button>
          <p className="muted" style={{ fontSize: 14 }}>Sudah punya akun? <Link to="/login">Masuk</Link></p>
        </form>
      </section>
    </main>
  );
}
