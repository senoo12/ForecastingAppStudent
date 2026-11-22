import Icon from '../Icon.jsx';

export default function ErrorState({ message, onRetry }) {
  return (
    <div className="alert warn">
      <span className="ico"><Icon name="alert" /></span>
      <div>
        <div className="t">Gagal memuat data</div>
        <div className="b">{message || 'Terjadi kesalahan, coba lagi.'}</div>
        {onRetry && <button type="button" className="btn sec sm" style={{ marginTop: 10 }} onClick={onRetry}>Coba lagi</button>}
      </div>
    </div>
  );
}
