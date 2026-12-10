/* Tema terang/gelap: pilihan pengguna, berlaku untuk kedua role (sekolah & kemendikbud).
   Disimpan di localStorage (bertahan antar sesi, tidak seperti token di sessionStorage)
   dan dibaca ulang lewat useSyncExternalStore, sama seperti pola lib/auth.js. */
import { useSyncExternalStore } from 'react';

const THEME_KEY = 'educast.theme';
const listeners = new Set();
const emit = () => listeners.forEach(l => l());
const subscribe = l => { listeners.add(l); return () => listeners.delete(l); };

function initialTheme() {
  const saved = localStorage.getItem(THEME_KEY);
  if (saved === 'light' || saved === 'dark') return saved;
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

let theme = initialTheme();

export const useTheme = () => useSyncExternalStore(subscribe, () => theme);

export function setTheme(next) {
  theme = next;
  localStorage.setItem(THEME_KEY, theme);
  emit();
}

export function toggleTheme() {
  setTheme(theme === 'dark' ? 'light' : 'dark');
}
