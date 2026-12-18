import { useEffect, useMemo, useState } from 'react';
import AppShell from '../../components/shell/AppShell.jsx';
import ErrorState from '../../components/ui/ErrorState.jsx';
import { metaApi } from '../../services/api.js';

const TITLES = {
  wajib: 'Kolom wajib & target',
  a: 'Domain A – Profil sekolah & wilayah',
  b: 'Domain B – Sumber daya & fasilitas',
  c: 'Domain C – Latar belakang siswa (bg*)',
  d: 'Domain D – Indikator asesmen & SES',
  lain: 'Kolom lain & dikecualikan',
};

const SHORT_TITLES = {
  wajib: 'Wajib',
  a: 'Domain A',
  b: 'Domain B',
  c: 'Domain C',
  d: 'Domain D',
  lain: 'Lainnya',
};

const KIND_BADGE = {
  angka: ['act', 'Angka'],
  kategori: ['md', 'Kategori'],
  pengenal: ['or', 'Pengenal'],
};

function matchesQuery(item, q) {
  if (!q) return true;
  const text = `${item.column} ${item.label || ''} ${item.meaning || ''} ${item.values_hint || ''}`.toLowerCase();
  return text.includes(q);
}

function FeatureTable({ items }) {
  return (
    <div className="tablewrap">
      <table>
        <thead>
          <tr>
            <th style={{ width: 170 }}>Kode kolom</th>
            <th style={{ width: '28%' }}>Nama fitur</th>
            <th>Penjelasan</th>
            <th style={{ width: 95 }}>Tipe</th>
          </tr>
        </thead>
        <tbody>
          {items.map(it => {
            const [cls, kindLabel] = KIND_BADGE[it.kind] || ['md', it.kind || '-'];
            return (
              <tr key={it.column}>
                <td><code>{it.column}</code></td>
                <td><b>{it.label || it.column}</b></td>
                <td>
                  <span>{it.meaning || '-'}</span>
                  {it.values_hint && (
                    <span className="muted" style={{ display: 'block', fontSize: 12, marginTop: 2 }}>
                      Format/nilai: {it.values_hint}
                    </span>
                  )}
                </td>
                <td><span className={`pill ${cls}`}>{kindLabel}</span></td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export default function DataMetodologi() {
  useEffect(() => { document.title = 'Data & Metodologi · EduCast'; }, []);
  const [state, setState] = useState({ data: null, error: null });
  const [query, setQuery] = useState('');
  const [domainFilter, setDomainFilter] = useState('all');

  useEffect(() => {
    metaApi.dataFormat()
      .then(data => setState({ data, error: null }))
      .catch(e => setState({ data: null, error: e.message }));
  }, []);

  const filteredDomains = useMemo(() => {
    const domains = state.data?.domains || [];
    const q = query.trim().toLowerCase();
    return domains
      .filter(d => domainFilter === 'all' || d.key === domainFilter)
      .map(d => {
        const baseItems = d.details?.length
          ? d.details
          : d.columns.map(c => ({ column: c, label: c, meaning: '', kind: 'kategori' }));
        const matchedItems = baseItems.filter(it => matchesQuery(it, q));
        const matchedGroups = (d.optional_groups || [])
          .map(g => {
            const gItems = g.details?.length
              ? g.details
              : g.columns.map(c => ({ column: c, label: c, meaning: '', kind: 'angka' }));
            return { ...g, items: gItems.filter(it => matchesQuery(it, q)) };
          })
          .filter(g => g.items.length > 0);
        return { ...d, items: matchedItems, optionalGroups: matchedGroups };
      })
      .filter(d => d.items.length > 0 || d.optionalGroups.length > 0);
  }, [state.data, query, domainFilter]);

  return (
    <AppShell nav="k-data">
      <h1>Data &amp; Metodologi</h1>
      <p className="lead">Sumber data, cara prediksi dibuat, serta arti setiap fitur pada masing-masing domain.</p>

      <div className="row">
        <div className="card grow1 stack">
          <h3 className="card-t">Sumber data</h3>
          <ul className="bullets"><li>Rapor Pendidikan</li><li>Asesmen Nasional</li><li>Dapodik</li></ul>
        </div>
        <div className="card grow1 stack">
          <h3 className="card-t">Metodologi</h3>
          <p>Model FT-Transformer dilatih pada data Rapor Pendidikan lintas tahun untuk memprediksi skor satu tahun ke depan, dengan evaluasi memakai SMAPE, MAE, dan RMSE.</p>
        </div>
      </div>

      <div className="stack" style={{ gap: 4 }}>
        <h2 style={{ fontSize: 20, fontWeight: 700 }}>Kamus &amp; detail fitur per domain</h2>
        <p className="lead">Penjelasan setiap kode kolom yang dipakai dalam data dan model prediksi agar mudah dipahami.</p>
      </div>

      {state.error ? (
        <ErrorState message={state.error} />
      ) : !state.data ? (
        <p className="muted">Memuat daftar fitur...</p>
      ) : (
        <div className="stack" style={{ gap: 12 }}>
          <div className="card stack" style={{ gap: 10 }}>
            <div className="row" style={{ gap: 12, alignItems: 'center', justifyContent: 'space-between' }}>
              <input
                placeholder="Cari kode atau arti fitur (mis. toc, saf, internet, disabilitas)..."
                value={query}
                onChange={e => setQuery(e.target.value)}
                style={{ maxWidth: 420 }}
              />
              <div className="sim-chips">
                <button
                  type="button"
                  className={`sim-chip ${domainFilter === 'all' ? 'on' : ''}`}
                  onClick={() => setDomainFilter('all')}
                >
                  Semua domain
                </button>
                {(state.data.domains || []).map(d => (
                  <button
                    key={d.key}
                    type="button"
                    className={`sim-chip ${domainFilter === d.key ? 'on' : ''}`}
                    onClick={() => setDomainFilter(d.key)}
                  >
                    {SHORT_TITLES[d.key] || d.title}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {filteredDomains.length === 0 ? (
            <div className="card">
              <p className="muted">Tidak ada fitur yang cocok dengan pencarian &ldquo;{query}&rdquo;.</p>
            </div>
          ) : (
            filteredDomains.map(d => {
              const totalCount = d.items.length + d.optionalGroups.reduce((a, g) => a + g.items.length, 0);
              return (
                <section key={d.key} className="card stack" style={{ gap: 12 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                    <div className="card-t">{TITLES[d.key] || d.title}</div>
                    <span className="pill act">{totalCount} fitur</span>
                  </div>
                  {d.items.length > 0 && <FeatureTable items={d.items} />}
                  {d.optionalGroups.map(g => (
                    <div key={g.title} className="stack" style={{ gap: 8, marginTop: 4 }}>
                      <b style={{ fontSize: 13.5 }}>{g.title}</b>
                      <FeatureTable items={g.items} />
                    </div>
                  ))}
                </section>
              );
            })
          )}
        </div>
      )}
    </AppShell>
  );
}
