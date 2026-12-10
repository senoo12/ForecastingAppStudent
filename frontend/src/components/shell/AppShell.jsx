import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import Icon from '../Icon.jsx';
import { useAuth, clearSession } from '../../lib/auth.js';
import { useTheme, toggleTheme } from '../../lib/theme.js';
import { authApi } from '../../services/api.js';

const NAV = {
  sekolah: [
    ['s-beranda', '/s-beranda', 'home', 'Beranda'],
    ['s-data', '/s-data', 'db', 'Data Sekolah'],
    ['s-model', '/s-model', 'info', 'Tentang Model'],
  ],
  kemendikbud: [
    ['k-beranda', '/k-beranda', 'home', 'Beranda'],
    ['k-cari', '/k-cari', 'search', 'Cari Sekolah'],
    ['k-forecast', '/k-forecast', 'trend', 'Forecast'],
    ['k-analisis', '/k-analisis', 'bars', 'Analisis & Prediksi'],
    ['k-peta', '/k-peta', 'map', 'Peta Wilayah'],
    ['k-rekom', '/k-rekom', 'list', 'Rekomendasi'],
    ['k-data', '/k-data', 'db', 'Data & Metodologi'],
    ['k-model', '/k-model', 'info', 'Tentang Model'],
    ['k-tentang', '/k-tentang', 'info', 'Tentang Aplikasi'],
  ],
};

const ROLE_LABEL = { sekolah: 'Sekolah', kemendikbud: 'Kemendikbud' };

/* Kerangka halaman setelah login: sidebar navy datar, header "Halo, {nama}" + badge peran + avatar.
   Tanpa breadcrumb (lihat educast-frontend-pages.md §0). nav = kunci menu aktif.
   Tema terang/gelap bisa dipilih pengguna lewat tombol di header (lib/theme.js), berlaku
   untuk kedua role karena AppShell dipakai di semua halaman setelah login. */
export default function AppShell({ nav, children }) {
  const { user } = useAuth();
  const theme = useTheme();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [avatarOpen, setAvatarOpen] = useState(false);
  const actionsRef = useRef(null);

  useEffect(() => {
    const onClick = e => { if (!actionsRef.current?.contains(e.target)) setAvatarOpen(false); };
    const onKey = e => { if (e.key === 'Escape') { setAvatarOpen(false); setMenuOpen(false); } };
    document.addEventListener('click', onClick);
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('click', onClick); document.removeEventListener('keydown', onKey); };
  }, []);
  useEffect(() => { setMenuOpen(false); }, [nav]);

  if (!user) return null;
  const items = NAV[user.role] || [];

  const doLogout = async () => {
    try { await authApi.logout(); } catch { /* token sudah tidak valid, lanjut saja */ }
    clearSession();
    navigate('/login');
  };

  return (
    <div className={`app${menuOpen ? ' nav-open' : ''}${theme === 'dark' ? ' dark' : ''}`}>
      <aside className="side" id="side">
        <Link className="brand" to={user.role === 'kemendikbud' ? '/k-beranda' : '/s-beranda'}>
          <img className="logo" src="/logo.png" alt="" width="36" height="36" />EduCast
        </Link>
        <nav className="nav" aria-label="Menu utama">
          {items.map(([key, to, icon, label]) => (
            <Link key={key} to={to} className={key === nav ? 'on' : ''} aria-current={key === nav ? 'page' : undefined}>
              <Icon name={icon} />{label}
            </Link>
          ))}
        </nav>
      </aside>
      {menuOpen && <div className="scrim" onClick={() => setMenuOpen(false)} />}

      <div className="main">
        <header className="top">
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, minWidth: 0 }}>
            <button className="iconbtn menu-btn" type="button" aria-label="Buka menu" aria-controls="side" onClick={() => setMenuOpen(o => !o)}><Icon name="menu" /></button>
            <span className="greet">Halo, {user.name}</span>
          </div>
          <div className="top-actions" ref={actionsRef}>
            <span className="badge a">{ROLE_LABEL[user.role]}</span>
            <button className="iconbtn" type="button" aria-label={theme === 'dark' ? 'Ganti ke tema terang' : 'Ganti ke tema gelap'} onClick={toggleTheme}>
              <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
            </button>
            <button className="avatar" type="button" aria-label="Akun" aria-expanded={avatarOpen} onClick={e => { e.stopPropagation(); setAvatarOpen(o => !o); }}>
              {(user.name || 'A')[0].toUpperCase()}
            </button>
            {avatarOpen && (
              <div className="pop" style={{ width: 260 }}>
                <div className="pop-h" style={{ fontWeight: 600, fontSize: 14, overflowWrap: 'anywhere' }}>
                  {user.name}<div className="muted" style={{ fontWeight: 400, fontSize: 13 }}>{user.email}</div>
                </div>
                {user.role === 'sekolah' && (
                  <Link className="pop-item" to="/s-profil" onClick={() => setAvatarOpen(false)} style={{ textDecoration: 'none' }}><Icon name="school" />Profil</Link>
                )}
                <button className="pop-item" type="button" onClick={doLogout}><Icon name="out" />Keluar</button>
              </div>
            )}
          </div>
        </header>
        <main className="content">{children}</main>
      </div>
    </div>
  );
}
