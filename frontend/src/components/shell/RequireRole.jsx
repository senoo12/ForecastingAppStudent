import { Navigate, useLocation } from 'react-router-dom';
import { useAuth, berandaOf } from '../../lib/auth.js';

/* Guard rute: prefix s- hanya untuk role=sekolah, k- hanya untuk role=kemendikbud (lihat doc §0).
   Belum punya token -> ke login (simpan rute tujuan). Peran salah -> beranda peran sendiri. */
export default function RequireRole({ role, children }) {
  const { token, user, ready } = useAuth();
  const location = useLocation();

  if (!ready) return null;
  if (!token || !user) return <Navigate to={`/login?next=${encodeURIComponent(location.pathname)}`} replace />;
  if (user.role !== role) return <Navigate to={berandaOf(user.role)} replace />;
  return children;
}
