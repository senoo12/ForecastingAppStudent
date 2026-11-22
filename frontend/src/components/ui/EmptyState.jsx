import Icon from '../Icon.jsx';

export default function EmptyState({ icon = 'file', title, text, action }) {
  return (
    <div className="empty">
      <Icon name={icon} size={36} />
      {title && <div className="card-t">{title}</div>}
      {text && <p className="muted" style={{ fontSize: 14 }}>{text}</p>}
      {action}
    </div>
  );
}
