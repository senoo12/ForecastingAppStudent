import { useEffect } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import LoginPage from './pages/LoginPage.jsx';
import RegisterPage from './pages/RegisterPage.jsx';
import BerandaSekolah from './pages/sekolah/BerandaSekolah.jsx';
import DataSekolah from './pages/sekolah/DataSekolah.jsx';
import ProfilSekolah from './pages/sekolah/ProfilSekolah.jsx';
import ModelPage from './pages/shared/ModelPage.jsx';
import BerandaKemendikbud from './pages/kemendikbud/BerandaKemendikbud.jsx';
import CariSekolah from './pages/kemendikbud/CariSekolah.jsx';
import ForecastKemendikbud from './pages/kemendikbud/ForecastKemendikbud.jsx';
import AnalisisPrediksi from './pages/kemendikbud/AnalisisPrediksi.jsx';
import PetaWilayah from './pages/kemendikbud/PetaWilayah.jsx';
import Rekomendasi from './pages/kemendikbud/Rekomendasi.jsx';
import DataMetodologi from './pages/kemendikbud/DataMetodologi.jsx';
import TentangAplikasi from './pages/kemendikbud/TentangAplikasi.jsx';
import RequireRole from './components/shell/RequireRole.jsx';
import ToastHost from './components/ui/Toast.jsx';
import { useAuth, setUser, clearSession, berandaOf } from './lib/auth.js';
import { authApi } from './services/api.js';

function RootRedirect() {
  const { token, user, ready } = useAuth();
  if (!ready) return null;
  return <Navigate to={token && user ? berandaOf(user.role) : '/login'} replace />;
}

export default function App() {
  const { token, ready } = useAuth();

  useEffect(() => {
    if (!token) { if (!ready) setUser(null); return; }
    authApi.me().then(setUser).catch(clearSession);
  }, [token]);

  if (!ready && token) return null;

  return (
    <>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        <Route path="/s-beranda" element={<RequireRole role="sekolah"><BerandaSekolah /></RequireRole>} />
        <Route path="/s-data" element={<RequireRole role="sekolah"><DataSekolah /></RequireRole>} />
        <Route path="/s-profil" element={<RequireRole role="sekolah"><ProfilSekolah /></RequireRole>} />
        <Route path="/s-model" element={<RequireRole role="sekolah"><ModelPage role="sekolah" /></RequireRole>} />

        <Route path="/k-beranda" element={<RequireRole role="kemendikbud"><BerandaKemendikbud /></RequireRole>} />
        <Route path="/k-cari" element={<RequireRole role="kemendikbud"><CariSekolah /></RequireRole>} />
        <Route path="/k-forecast" element={<RequireRole role="kemendikbud"><ForecastKemendikbud /></RequireRole>} />
        <Route path="/k-analisis" element={<RequireRole role="kemendikbud"><AnalisisPrediksi /></RequireRole>} />
        <Route path="/k-peta" element={<RequireRole role="kemendikbud"><PetaWilayah /></RequireRole>} />
        <Route path="/k-rekom" element={<RequireRole role="kemendikbud"><Rekomendasi /></RequireRole>} />
        <Route path="/k-data" element={<RequireRole role="kemendikbud"><DataMetodologi /></RequireRole>} />
        <Route path="/k-model" element={<RequireRole role="kemendikbud"><ModelPage role="kemendikbud" /></RequireRole>} />
        <Route path="/k-tentang" element={<RequireRole role="kemendikbud"><TentangAplikasi /></RequireRole>} />

        <Route path="/" element={<RootRedirect />} />
        <Route path="*" element={<RootRedirect />} />
      </Routes>
      <ToastHost />
    </>
  );
}
