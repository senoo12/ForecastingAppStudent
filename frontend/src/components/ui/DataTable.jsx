import EmptyState from './EmptyState.jsx';

/* columns: [{key, label, render?(row)}]. meta: {page, per_page, total, total_pages} dari API. */
export default function DataTable({ columns, rows, meta, onPageChange, onRowClick, emptyText = 'Belum ada data.' }) {
  if (!rows.length) return <EmptyState text={emptyText} />;

  return (
    <div className="stack" style={{ gap: 10 }}>
      <div className="tablewrap">
        <table>
          <thead>
            <tr>{columns.map(c => <th key={c.key}>{c.label}</th>)}</tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={row.id ?? i} onClick={onRowClick ? () => onRowClick(row) : undefined} style={onRowClick ? { cursor: 'pointer' } : undefined}>
                {columns.map(c => <td key={c.key}>{c.render ? c.render(row) : row[c.key]}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {meta && meta.total_pages > 1 && (
        <div className="pagination">
          <span>Hal {meta.page} / {meta.total_pages} &middot; {meta.total} baris</span>
          <div className="steps-btns">
            <button type="button" className="btn sec sm" disabled={meta.page <= 1} onClick={() => onPageChange(meta.page - 1)}>&lsaquo; Sebelumnya</button>
            <button type="button" className="btn sec sm" disabled={meta.page >= meta.total_pages} onClick={() => onPageChange(meta.page + 1)}>Berikutnya &rsaquo;</button>
          </div>
        </div>
      )}
    </div>
  );
}
