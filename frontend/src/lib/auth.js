/* Sesi login: token disimpan di memori + sessionStorage, dibaca lagi saat app dibuka
   lewat GET /auth/me (lihat App.jsx). Role menentukan prefix rute yang boleh diakses. */
import { useSyncExternalStore } from 'react';

const TOKEN_KEY = 'educast.token';
const listeners = new Set();
const emit = () => listeners.forEach(l => l());
const subscribe = l => { listeners.add(l); return () => listeners.delete(l); };

let state = { token: sessionStorage.getItem(TOKEN_KEY) || null, user: null, ready: false };

export const useAuth = () => useSyncExternalStore(subscribe, () => state);
export const getAuth = () => state;

export function setToken(token) {
  state = { ...state, token };
  if (token) sessionStorage.setItem(TOKEN_KEY, token);
  else sessionStorage.removeItem(TOKEN_KEY);
  emit();
}

export function setUser(user) {
  state = { ...state, user, ready: true };
  emit();
}

export function clearSession() {
  state = { token: null, user: null, ready: true };
  sessionStorage.removeItem(TOKEN_KEY);
  emit();
}

export const berandaOf = role => (role === 'kemendikbud' ? '/k-beranda' : '/s-beranda');
