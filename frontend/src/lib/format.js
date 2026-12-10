/* Format angka dan tanggal sesuai konvensi tampilan di educast-frontend-pages.md:
   skor 1 desimal dengan koma (62,3), angka besar pakai titik ribuan (436.897). */
export const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const fmt = (n, d = 1) => Number(n).toLocaleString('id-ID', { minimumFractionDigits: d, maximumFractionDigits: d });
export const fmtInt = n => Number(n).toLocaleString('id-ID');
export const fmtSize = b => b < 1024 ? b + ' B' : b < 1048576 ? (b / 1024).toFixed(1).replace('.', ',') + ' KB' : (b / 1048576).toFixed(1).replace('.', ',') + ' MB';
export const fmtDate = ts => new Intl.DateTimeFormat('id-ID', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(ts));
export const sign = n => (n > 0 ? '+' : '') + fmt(n);
