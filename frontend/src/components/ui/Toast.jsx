import { useToasts, dismiss } from '../../lib/toast.js';

export default function ToastHost() {
  const items = useToasts();
  if (!items.length) return null;
  return (
    <div className="toasts" role="status" aria-live="polite">
      {items.map(t => (
        <div key={t.id} className={`toast ${t.type}`} onClick={() => dismiss(t.id)}>{t.message}</div>
      ))}
    </div>
  );
}
