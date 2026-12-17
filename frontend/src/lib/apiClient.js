import axios from 'axios';
import { getAuth, clearSession, berandaOf } from './auth.js';
import { toast } from './toast.js';

function normalizeBaseUrl(raw) {
  const val = (raw || '').trim().replace(/\/+$/, '');
  if (!val) return 'http://localhost:8000/api/v1';
  if (/^https?:\/\//i.test(val) || val.startsWith('/')) return val;
  return `http://${val}`;
}

export const API_BASE_URL = normalizeBaseUrl(import.meta.env.VITE_API_BASE_URL);

export const api = axios.create({ baseURL: API_BASE_URL, timeout: 30000 });

api.interceptors.request.use(config => {
  const { token } = getAuth();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

/* 401: sesi habis/invalid -> ke login, simpan rute tujuan agar bisa kembali setelah masuk lagi.
   403: peran tidak cocok dengan endpoint -> ke beranda peran sendiri.
   5xx: tampilkan toast umum. Error lain diteruskan agar komponen pemanggil bisa menampilkan pesan dari server. */
api.interceptors.response.use(
  res => res,
  err => {
    const status = err.response?.status;
    if (status === 401) {
      const target = location.hash.replace(/^#/, '') || '/';
      clearSession();
      location.hash = `#/login?next=${encodeURIComponent(target)}`;
    } else if (status === 403) {
      const role = getAuth().user?.role;
      if (role) location.hash = `#${berandaOf(role)}`;
    } else if (status >= 500) {
      toast('Terjadi kesalahan, coba lagi.');
    }
    return Promise.reject(err);
  }
);

/* Ubah error axios jadi Error berpesan Indonesia. `detail`/`message` sudah berbahasa Indonesia dari backend. */
export function toError(e) {
  if (!e.response) return new Error(`Server tidak dapat dihubungi (${API_BASE_URL}). Pastikan backend sudah berjalan.`);
  const data = e.response.data;
  const msg = data?.message || (typeof data?.detail === 'string' ? data.detail : null)
    || (Array.isArray(data?.detail) ? data.detail.map(x => x.msg).join('; ') : null)
    || `Permintaan gagal (kode ${e.response.status}).`;
  const error = new Error(msg);
  error.code = data?.code;
  error.details = data?.details;
  error.status = e.response.status;
  return error;
}
