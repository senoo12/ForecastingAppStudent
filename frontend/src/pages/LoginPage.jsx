import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import AuthHero from '../components/auth/AuthHero.jsx';
import Icon from '../components/Icon.jsx';
import { authApi } from '../services/api.js';
import { setToken, setUser, berandaOf } from '../lib/auth.js';

const ROLES = [['sekolah', 'Sekolah'], ['kemendikbud', 'Kemendikbud']];

export default function LoginPage() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [role, setRole] = useState(params.get('role') === 'kemendikbud' ? 'kemendikbud' : 'sekolah');
  const [email, setEmail] = useState(params.get('email') || '');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [err, setErr] = useState({ email: '', password: '', form: '' });
  const [busy, setBusy] = useState(false);

  useEffect(() => { document.title = 'Masuk · EduCast'; }, []);

  const submit = async e => {
    e.preventDefault();
    const em = email.trim();
    const eMsg = !em ? 'Email wajib diisi.' : !/^\S+@\S+\.\S+$/.test(em) ? 'Format email belum benar.' : '';
    const pMsg = !password ? 'Kata sandi wajib diisi.' : '';
    setErr({ email: eMsg, password: pMsg, form: '' });
    if (eMsg || pMsg) return;
    setBusy(true);
    try {
      const res = await authApi.login(role, em, password);
      setToken(res.access_token);
      setUser(res.user);
      navigate(params.get('next') || berandaOf(res.user.role), { replace: true });
    } catch (e) {
      setErr({ email: '', password: '', form: e.message });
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
            <h2 style={{ fontSize: 28, fontWeight: 800 }}>Masuk</h2>
            <p className="muted">Pilih peran, lalu masuk dengan akun Anda.</p>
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
            <label htmlFor="email">Email</label>
            <input id="email" type="email" autoComplete="username" placeholder="nama@email.com" value={email} onChange={e => setEmail(e.target.value)} aria-invalid={!!err.email} aria-describedby="emailErr" />
            <span className="err" id="emailErr" role="alert">{err.email}</span>
          </div>
          <div className="field">
            <label htmlFor="sandi">Kata sandi</label>
            <div className="pwfield">
              <input id="sandi" type={showPw ? 'text' : 'password'} autoComplete="current-password" placeholder="Kata sandi" value={password} onChange={e => setPassword(e.target.value)} aria-invalid={!!err.password} aria-describedby="sandiErr" />
              <button type="button" className="pwtoggle" aria-label={showPw ? 'Sembunyikan kata sandi' : 'Tampilkan kata sandi'} onClick={() => setShowPw(s => !s)}>
                <Icon name={showPw ? 'eye-off' : 'eye'} size={16} />
              </button>
            </div>
            <span className="err" id="sandiErr" role="alert">{err.password}</span>
          </div>
          <button className="btn lg" type="submit" disabled={busy}>Masuk</button>
          <p className="muted" style={{ fontSize: 14 }}>Belum punya akun? <Link to="/register">Daftar</Link></p>
        </form>
      </section>
    </main>
  );
}
