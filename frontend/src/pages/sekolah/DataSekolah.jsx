import { useEffect, useMemo, useRef, useState } from 'react';
import AppShell from '../../components/shell/AppShell.jsx';
import Icon from '../../components/Icon.jsx';
import DataTable from '../../components/ui/DataTable.jsx';
import Modal from '../../components/ui/Modal.jsx';
import EmptyState from '../../components/ui/EmptyState.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import { fmt, fmtInt, fmtDate } from '../../lib/format.js';
import { toast } from '../../lib/toast.js';
import { recordsApi, uploadsApi, metaApi } from '../../services/api.js';

const DOMAIN_TITLES = {
  wajib: ['Kolom wajib & target', 'Kolom yang harus ada pada setiap baris, ditambah pengenal siswa.'],
  a: ['Domain A – Profil sekolah & wilayah', 'Kolom kategorikal tentang sekolah dan wilayah.'],
  b: ['Domain B – Sumber daya & fasilitas', 'Angka, kecuali ketersediaan_internet dan ketersediaan_listrik yang berupa kategori.'],
  c: ['Domain C – Latar belakang siswa (bg*)', 'bg13 dan bg14 dikecualikan.'],
  d: ['Domain D – Indikator asesmen & SES', 'Kolom angka indikator asesmen dan SES siswa.'],
  lain: ['Kolom lain & dikecualikan', 'Kolom yang tidak termasuk domain.'],
};

function useDebounced(value, ms) {
  const [v, setV] = useState(value);
  useEffect(() => { const t = setTimeout(() => setV(value), ms); return () => clearTimeout(t); }, [value, ms]);
  return v;
}

export default function DataSekolah() {
  useEffect(() => { document.title = 'Data Sekolah · EduCast'; }, []);

  const [summary, setSummary] = useState(null);
  const [summaryErr, setSummaryErr] = useState(null);
  const [domains, setDomains] = useState(null);
  const [colDetails, setColDetails] = useState({});
  const [showUpload, setShowUpload] = useState(false);
  const [modal, setModal] = useState(null); // 'riwayat' | {kind:'siswa', id} | {kind:'domain', key} | {kind:'kamus', domain, title}
  const [deleteConfirm, setDeleteConfirm] = useState('');
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);

  const loadSummary = () => { recordsApi.summary().then(setSummary).catch(e => setSummaryErr(e.message)); };
  useEffect(() => {
    loadSummary();
    metaApi.dataFormat().then(d => {
      setDomains(d.domains);
      setColDetails(d.column_details || {});
    }).catch(() => {});
  }, []);

  // --- tabel siswa ---
  const [q, setQ] = useState('');
  const qd = useDebounced(q, 300);
  const [tahun, setTahun] = useState('');
  const [page, setPage] = useState(1);
  const [records, setRecords] = useState({ rows: [], meta: null, loading: true, error: null });

  const loadRecords = () => {
    setRecords(s => ({ ...s, loading: true, error: null }));
    recordsApi.list({ q: qd || undefined, tahun: tahun || undefined, page, per_page: 20 })
      .then(res => setRecords({ rows: res.data, meta: res.meta, loading: false, error: null }))
      .catch(e => setRecords(s => ({ ...s, loading: false, error: e.message })));
  };
  useEffect(() => { loadRecords(); }, [qd, tahun, page]);
  useEffect(() => { setPage(1); }, [qd, tahun]);

  const refreshAll = () => { loadSummary(); loadRecords(); };

  return (
    <AppShell nav="s-data">
      <div className="page-h">
        <div>
          <h1>Data Sekolah</h1>
          <p className="lead">Kelola data siswa dan lihat format data per kategori. Kunci unik: kd_siswa.</p>
        </div>
        <div className="actions">
          <button type="button" className="btn" onClick={() => setShowUpload(s => !s)}>Unggah / tambah data</button>
          <button type="button" className="btn sec" onClick={() => setModal('riwayat')}>Riwayat</button>
          <button type="button" className="btn danger" onClick={() => setShowDeleteConfirm(true)}>Hapus semua data</button>
        </div>
      </div>

      {showDeleteConfirm && (
        <Modal title="Hapus semua data" onClose={() => setShowDeleteConfirm(false)}>
          <p>Ketik <b>HAPUS</b> untuk menghapus seluruh data siswa sekolah Anda. Tindakan ini tidak dapat dibatalkan.</p>
          <input value={deleteConfirm} onChange={e => setDeleteConfirm(e.target.value)} placeholder="HAPUS" style={{ margin: '12px 0' }} />
          <div className="actions">
            <button type="button" className="btn danger" disabled={deleteConfirm !== 'HAPUS'}
              onClick={async () => {
                try { await recordsApi.deleteAll(); toast('Seluruh data dihapus.', 'success'); setShowDeleteConfirm(false); setDeleteConfirm(''); refreshAll(); }
                catch (e) { toast(e.message); }
              }}>Ya, hapus</button>
            <button type="button" className="btn sec" onClick={() => setShowDeleteConfirm(false)}>Batal</button>
          </div>
        </Modal>
      )}

      {showUpload && <UploadPanel onDone={() => { setShowUpload(false); refreshAll(); }} />}

      <div className="card">
        <h3 className="card-t">Ringkasan per tahun</h3>
        {summaryErr ? <ErrorState message={summaryErr} onRetry={loadSummary} /> : !summary ? null : summary.years.length === 0 ? (
          <EmptyState text="Belum ada data. Unggah berkas CSV di atas." />
        ) : (
          <div className="tablewrap">
            <table>
              <thead><tr><th>Tahun</th><th>Siswa</th><th>Rata-rata LIT</th><th>Rata-rata NUM</th></tr></thead>
              <tbody>
                {summary.years.map(y => (
                  <tr key={y.year}><td>{y.year}</td><td>{fmtInt(y.students)}</td><td>{fmt(y.lit)}</td><td>{fmt(y.num)}</td></tr>
                ))}
              </tbody>
            </table>
            <p className="note muted" style={{ fontSize: 13, marginTop: 8 }}>Total siswa: {fmtInt(summary.student_count)}</p>
          </div>
        )}
      </div>

      <div className="card">
        <h3 className="card-t">Data per siswa</h3>
        <div className="row" style={{ gap: 12, marginBottom: 12 }}>
          <input placeholder="Cari kd_siswa" value={q} onChange={e => setQ(e.target.value)} style={{ maxWidth: 260 }} />
          <select value={tahun} onChange={e => setTahun(e.target.value)} style={{ maxWidth: 160 }}>
            <option value="">Semua tahun</option>
            {(summary?.years || []).map(y => <option key={y.year} value={y.year}>{y.year}</option>)}
          </select>
        </div>
        {records.error ? <ErrorState message={records.error} onRetry={loadRecords} /> : (
          <DataTable
            columns={[
              { key: 'kd_siswa', label: 'Kode siswa' }, { key: 'tahun', label: 'Tahun' },
              { key: 'jenis_sek', label: 'Jenis sekolah', render: r => r.jenis_sek ?? '-' },
              { key: 'sts_sek', label: 'Status sekolah', render: r => r.sts_sek ?? '-' },
              { key: 'lit', label: 'Literasi', render: r => fmt(r.lit) }, { key: 'num', label: 'Numerasi', render: r => fmt(r.num) },
              { key: 'detail', label: '', render: r => <button type="button" className="btn sec sm" onClick={() => setModal({ kind: 'siswa', id: r.id })}>Detail</button> },
            ]}
            rows={records.rows}
            meta={records.meta}
            onPageChange={setPage}
            emptyText="Belum ada data. Unggah berkas CSV di atas."
          />
        )}
      </div>

      <div className="stack" style={{ gap: 4 }}>
        <h2 style={{ fontSize: 20, fontWeight: 700 }}>Format data per kategori</h2>
        <p className="lead">Nama kolom harus persis (huruf kecil, tanpa spasi). Kolom yang tidak disertakan diisi otomatis oleh model. Tekan Detail untuk melihat data siswa per kategori.</p>
      </div>
      <div className="row equal">
        {(domains || []).map(d => {
          const [title, desc] = DOMAIN_TITLES[d.key] || [d.title, ''];
          return (
            <section key={d.key} className="card stack grow1" style={{ gap: 10 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                <div className="card-t">{title}</div>
                <span className="pill act">{d.columns.length} kolom</span>
              </div>
              <p className="muted" style={{ fontSize: 13 }}>{desc}</p>
              <div className="tags" style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                {d.columns.map(c => {
                  const info = colDetails[c];
                  return (
                    <code key={c} title={info ? `${info.label}: ${info.meaning}` : c}>
                      {c}
                    </code>
                  );
                })}
              </div>
              <div className="actions" style={{ marginTop: 'auto' }}>
                <button type="button" className="btn sec sm" onClick={() => setModal({ kind: 'kamus', domain: d, title })}>Arti kolom</button>
                <button type="button" className="btn sec sm" onClick={() => setModal({ kind: 'domain', key: d.key, title })}>Data siswa</button>
              </div>
            </section>
          );
        })}
      </div>

      {modal === 'riwayat' && <RiwayatModal onClose={() => setModal(null)} />}
      {modal?.kind === 'siswa' && <SiswaModal id={modal.id} colDetails={colDetails} onClose={() => setModal(null)} />}
      {modal?.kind === 'domain' && <DomainModal domainKey={modal.key} title={modal.title} colDetails={colDetails} onClose={() => setModal(null)} />}
      {modal?.kind === 'kamus' && <KamusModal domain={modal.domain} title={modal.title} onClose={() => setModal(null)} />}
    </AppShell>
  );
}

function UploadPanel({ onDone }) {
  const [mode, setMode] = useState('tambah');
  const [file, setFile] = useState(null);
  const [csvText, setCsvText] = useState('');
  const [busy, setBusy] = useState(false);
  const [fileErr, setFileErr] = useState('');
  const [result, setResult] = useState(null);
  const inputRef = useRef(null);

  const validate = async () => {
    setFileErr(''); setResult(null); setBusy(true);
    try {
      const res = await uploadsApi.validate(mode, file ? { file } : { csvText });
      setResult(res);
    } catch (e) {
      if (e.code === 'missing_required_columns') setFileErr(`Kolom berikut tidak ditemukan: ${e.details?.missing?.join(', ') || ''}.`);
      else if (e.code === 'unknown_columns') setFileErr(`Kolom tidak dikenal: ${e.details?.unknown?.join(', ') || ''}.`);
      else setFileErr(e.message);
    } finally { setBusy(false); }
  };

  const commit = async () => {
    setBusy(true);
    try {
      const log = await uploadsApi.commit(result.upload_id);
      toast(`Berhasil: ${fmtInt(log.rows_added)} baris ditambahkan, ${fmtInt(log.rows_rejected)} ditolak.`, 'success');
      onDone();
    } catch (e) {
      if (e.status === 410) setFileErr('Hasil pemeriksaan kedaluwarsa, periksa ulang.');
      else if (e.code === 'data_changed') setFileErr('Data berubah sejak diperiksa, periksa ulang.');
      else toast(e.message);
    } finally { setBusy(false); }
  };

  const cancel = async () => {
    if (result?.upload_id) { try { await uploadsApi.cancel(result.upload_id); } catch { /* sudah tidak berlaku */ } }
    setResult(null);
  };

  return (
    <div className="card stack">
      <h3 className="card-t">Unggah / perbarui data</h3>
      <div className="row equal">
        {[
          ['tambah', 'Tambah data', 'Baris dengan kd_siswa baru ditambahkan. kd_siswa yang sudah ada ditolak: tidak ditambahkan dan tidak menimpa data lama.'],
          ['ganti', 'Ganti semua data', 'Seluruh data lama dihapus, lalu diganti dengan isi file ini.'],
        ].map(([key, title, desc]) => (
          <label key={key} className="card grow1" style={{ cursor: 'pointer', borderColor: mode === key ? 'var(--primary)' : 'var(--border)' }}>
            <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
              <input type="radio" name="mode" checked={mode === key} onChange={() => setMode(key)} style={{ width: 'auto', margin: '3px 0 0' }} />
              <div><div className="card-t">{title}</div><p className="muted" style={{ fontSize: 13 }}>{desc}</p></div>
            </div>
          </label>
        ))}
      </div>

      <div className="actions">
        <input ref={inputRef} type="file" accept=".csv" hidden onChange={e => { setFile(e.target.files[0] || null); setResult(null); }} />
        <button type="button" className="btn sec" onClick={() => inputRef.current.click()}>Pilih File</button>
        <span className="muted" style={{ fontSize: 13, alignSelf: 'center' }}>{file ? file.name : 'atau tempel isi CSV di bawah'}</span>
      </div>
      <textarea rows={4} placeholder="kd_siswa,tahun,lit,num,..." value={csvText} onChange={e => { setCsvText(e.target.value); setResult(null); }}
        style={{ width: '100%', padding: 10, border: '1px solid var(--border-strong)', borderRadius: 'var(--radius-sm)', font: '13px ui-monospace,monospace' }} />
      <p className="note muted" style={{ fontSize: 12 }}>Aturan kolom dan pilihan nilai ada di kartu kategori di bawah.</p>

      {fileErr && <div className="alert warn"><span className="ico"><Icon name="alert" /></span><div className="b">{fileErr}</div></div>}

      <div className="actions">
        <button type="button" className="btn" disabled={busy || (!file && !csvText.trim())} onClick={validate}>Periksa data</button>
      </div>

      {result && (
        <div className="card stack" style={{ background: 'var(--bg)' }}>
          <h3 className="card-t">Hasil pemeriksaan</h3>
          <div className="kpis" style={{ gridTemplateColumns: 'repeat(3,1fr)' }}>
            <div className="kpi"><b>{fmtInt(result.total_rows)}</b><span>Total baris</span></div>
            <div className="kpi k2"><b>{fmtInt(result.valid_rows)}</b><span>Valid</span></div>
            <div className="kpi k4"><b>{fmtInt(result.rejected_rows)}</b><span>Ditolak</span></div>
          </div>
          {mode === 'ganti' && result.existing_rows_replaced != null && (
            <div className="alert warn"><span className="ico"><Icon name="alert" /></span><div className="b">Mode ganti semua: {fmtInt(result.existing_rows_replaced)} baris data lama akan dihapus dan diganti {fmtInt(result.valid_rows)} baris dari file ini.</div></div>
          )}
          {result.rejections.length > 0 && (
            <div className="tablewrap">
              <table>
                <thead><tr><th>Baris</th><th>Kd_siswa</th><th>Alasan ditolak</th></tr></thead>
                <tbody>{result.rejections.slice(0, 10).map((r, i) => <tr key={i}><td>{r.line}</td><td>{r.kd_siswa}</td><td>{r.reason}</td></tr>)}</tbody>
              </table>
              {result.rejected_rows > result.rejections.length && <p className="note muted" style={{ fontSize: 12 }}>Menampilkan {result.rejections.length} dari {result.rejected_rows}.</p>}
            </div>
          )}
          <div className="actions">
            <button type="button" className="btn" disabled={busy || result.valid_rows === 0} onClick={commit}>
              {mode === 'ganti' ? 'Ganti semua data' : `Tambahkan ${fmtInt(result.valid_rows)} baris`}
            </button>
            <button type="button" className="btn sec" onClick={cancel}>Batal</button>
          </div>
        </div>
      )}
    </div>
  );
}

function RiwayatModal({ onClose }) {
  const [logs, setLogs] = useState({ rows: [], loading: true, error: null });
  useEffect(() => { uploadsApi.list({ per_page: 50 }).then(r => setLogs({ rows: r.data, loading: false, error: null })).catch(e => setLogs({ rows: [], loading: false, error: e.message })); }, []);
  const MODE_LABEL = { tambah: 'Tambah', ganti: 'Ganti semua', hapus: 'Hapus semua' };
  return (
    <Modal title="Riwayat Unggahan" onClose={onClose}>
      {logs.error ? <ErrorState message={logs.error} /> : logs.rows.length === 0 ? <EmptyState text="Belum ada riwayat." /> : (
        <div className="tablewrap">
          <table>
            <thead><tr><th>Waktu</th><th>Sumber</th><th>Mode</th><th>Ditambahkan</th><th>Ditolak</th></tr></thead>
            <tbody>{logs.rows.map(l => (
              <tr key={l.id}><td>{fmtDate(l.created_at)}</td><td>{l.source || '-'}</td><td><span className="pill act">{MODE_LABEL[l.mode]}</span></td><td>{fmtInt(l.rows_added)}</td><td>{fmtInt(l.rows_rejected)}</td></tr>
            ))}</tbody>
          </table>
        </div>
      )}
    </Modal>
  );
}

const GROUP_LABEL = { a: 'A', b: 'B', c: 'C', d: 'D', lain: 'Lain' };

function SiswaModal({ id, colDetails, onClose }) {
  const [data, setData] = useState(null);
  const [err, setErr] = useState(null);
  useEffect(() => { recordsApi.get(id).then(setData).catch(e => setErr(e.message)); }, [id]);
  return (
    <Modal title={`Detail siswa – ${data?.kd_siswa ?? ''}`} onClose={onClose}>
      {err ? <ErrorState message={err} /> : !data ? null : (
        <div className="stack">
          <div className="callout">Tahun {data.tahun} &middot; Literasi {fmt(data.lit)} &middot; Numerasi {fmt(data.num)}</div>
          {['a', 'b', 'c', 'd', 'lain'].map(g => {
            const obj = data[g === 'lain' ? 'lain' : `domain_${g}`] || {};
            const entries = Object.entries(obj).filter(([, v]) => v !== null && v !== undefined && v !== '');
            if (!entries.length) return null;
            return (
              <div key={g}>
                <h4>Domain {GROUP_LABEL[g]}</h4>
                <div className="tablewrap">
                  <table>
                    <thead><tr><th>Fitur</th><th>Nilai</th></tr></thead>
                    <tbody>
                      {entries.map(([k, v]) => {
                        const info = colDetails?.[k];
                        return (
                          <tr key={k}>
                            <td>
                              <b>{info?.label || k}</b>{' '}
                              <code style={{ fontSize: 11.5 }}>{k}</code>
                              {info?.meaning && <span className="muted" style={{ display: 'block', fontSize: 12 }}>{info.meaning}</span>}
                            </td>
                            <td style={{ whiteSpace: 'nowrap' }}>{String(v)}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </Modal>
  );
}

function KamusModal({ domain, title, onClose }) {
  const KIND_LABEL = { angka: 'Angka', kategori: 'Kategori', pengenal: 'Pengenal' };
  const items = domain.details?.length
    ? domain.details
    : domain.columns.map(c => ({ column: c, label: c, meaning: '-', kind: 'kategori' }));
  return (
    <Modal title={`Arti kolom – ${title}`} onClose={onClose}>
      <div className="stack" style={{ gap: 12 }}>
        <div className="tablewrap">
          <table>
            <thead>
              <tr><th>Kode</th><th>Nama fitur</th><th>Penjelasan</th><th>Tipe</th></tr>
            </thead>
            <tbody>
              {items.map(it => (
                <tr key={it.column}>
                  <td><code>{it.column}</code></td>
                  <td><b>{it.label}</b></td>
                  <td>
                    <span>{it.meaning}</span>
                    {it.values_hint && (
                      <span className="muted" style={{ display: 'block', fontSize: 12 }}>
                        Format/nilai: {it.values_hint}
                      </span>
                    )}
                  </td>
                  <td>{KIND_LABEL[it.kind] || it.kind}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {(domain.optional_groups || []).map(g => (
          <div key={g.title} className="stack" style={{ gap: 6 }}>
            <b>{g.title}</b>
            <div className="tablewrap">
              <table>
                <thead><tr><th>Kode</th><th>Nama fitur</th><th>Penjelasan</th><th>Tipe</th></tr></thead>
                <tbody>
                  {(g.details || []).map(it => (
                    <tr key={it.column}>
                      <td><code>{it.column}</code></td>
                      <td><b>{it.label}</b></td>
                      <td>{it.meaning}</td>
                      <td>{KIND_LABEL[it.kind] || it.kind}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))}
      </div>
    </Modal>
  );
}

function DomainModal({ domainKey, title, colDetails, onClose }) {
  const [page, setPage] = useState(1);
  const [state, setState] = useState({ columns: [], rows: [], meta: null, loading: true, error: null });
  useEffect(() => {
    setState(s => ({ ...s, loading: true }));
    recordsApi.domain(domainKey, { page, per_page: 50 })
      .then(r => setState({ columns: r.columns, rows: r.data, meta: r.meta, loading: false, error: null }))
      .catch(e => setState(s => ({ ...s, loading: false, error: e.message })));
  }, [domainKey, page]);

  return (
    <Modal title={`Detail data siswa – ${title}`} onClose={onClose}>
      {state.error ? <ErrorState message={state.error} /> : (
        <DataTable
          columns={[
            { key: 'kd_siswa', label: 'Kode siswa' }, { key: 'tahun', label: 'Tahun' },
            ...state.columns.map(c => {
              const info = colDetails?.[c];
              return {
                key: c,
                label: info ? (
                  <span title={`${info.label}: ${info.meaning}`}>
                    {info.label} <code style={{ fontSize: 11, fontWeight: 400 }}>{c}</code>
                  </span>
                ) : c,
                render: r => r.values[c] ?? '-',
              };
            }),
          ]}
          rows={state.rows}
          meta={state.meta}
          onPageChange={setPage}
          emptyText="Belum ada data."
        />
      )}
      {state.meta && <p className="note muted" style={{ fontSize: 12 }}>Menampilkan {state.rows.length} dari {state.meta.total} siswa &middot; {state.columns.length} kolom.</p>}
    </Modal>
  );
}
