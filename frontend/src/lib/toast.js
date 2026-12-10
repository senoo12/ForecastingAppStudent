import { useSyncExternalStore } from 'react';

let items = [];
const listeners = new Set();
const emit = () => listeners.forEach(l => l());
const subscribe = l => { listeners.add(l); return () => listeners.delete(l); };

export const useToasts = () => useSyncExternalStore(subscribe, () => items);

export function toast(message, type = 'error') {
  const id = Date.now() + Math.random();
  items = [...items, { id, message, type }];
  emit();
  setTimeout(() => dismiss(id), 5000);
}

export function dismiss(id) {
  items = items.filter(t => t.id !== id);
  emit();
}
