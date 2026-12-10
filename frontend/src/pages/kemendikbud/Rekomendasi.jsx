import { useEffect, useState } from 'react';
import AppShell from '../../components/shell/AppShell.jsx';
import Tabs from '../../components/ui/Tabs.jsx';

const RECS = [
  ['Penguatan Pembelajaran', 'Asesmen formatif, pembelajaran kontekstual, dan pendampingan guru.', 'hi'],
  ['Pengembangan Kompetensi Guru', 'Strategi pembelajaran aktif dan pemanfaatan TIK.', 'hi'],
  ['Peningkatan Budaya Literasi', 'Perluas akses bacaan, program literasi sekolah, dan kolaborasi dengan orang tua.', 'md'],
  ['Asesmen Diagnostik Berkala', 'Pantau capaian literasi dan numerasi siswa untuk intervensi lebih dini.', 'md'],
  ['Pemanfaatan Data Berkelanjutan', 'Gunakan hasil prediksi dalam siklus identifikasi, refleksi, dan benahi.', 'md'],
];
const FAKTOR = [['Skor tahun lalu', 34], ['Rasio pendidik-peserta didik', 21], ['Pendidik bersertifikasi', 16], ['Ketersediaan internet', 12]];
const TABS = [['prioritas', 'Rekomendasi Prioritas'], ['faktor', 'Faktor yang Memengaruhi'], ['praktik', 'Praktik Baik Serupa']];

export default function Rekomendasi() {
  useEffect(() => { document.title = 'Rekomendasi · EduCast'; }, []);
  const [tab, setTab] = useState('prioritas');

  return (
    <AppShell nav="k-rekom">
      <h1>Rekomendasi Peningkatan</h1>
      <p className="lead">Dibuat berdasarkan hasil prediksi, faktor dominan, dan praktik baik secara umum.</p>

      <div className="card stack">
        <Tabs tabs={TABS} active={tab} onChange={setTab} />
        {tab === 'prioritas' && (
          <div className="stack">
            <div className="callout">Fokus umum: literasi dan numerasi dengan kategori Kurang atau Perlu Perhatian perlu mendapat perhatian lebih.</div>
            {RECS.map((r, i) => (
              <div key={r[0]} className="row" style={{ gap: 14, padding: '10px 0', borderBottom: i < RECS.length - 1 ? '1px solid var(--border)' : 0, alignItems: 'flex-start' }}>
                <span className="avatar" style={{ width: 28, height: 28, fontSize: 12, display: 'grid', placeItems: 'center' }}>{i + 1}</span>
                <div style={{ flex: 1 }}><b>{r[0]}</b><p className="muted" style={{ fontSize: 13, margin: '2px 0 0' }}>{r[1]}</p></div>
                <span className={`pill ${r[2]}`}>Prioritas {r[2] === 'hi' ? 'Tinggi' : 'Sedang'}</span>
              </div>
            ))}
          </div>
        )}
        {tab === 'faktor' && (
          <div className="stack">
            {FAKTOR.map(([label, pct]) => (
              <div key={label} className="row" style={{ gap: 10, alignItems: 'center' }}>
                <span style={{ width: 200, fontSize: 13 }}>{label}</span>
                <div style={{ flex: 1, height: 10, background: 'var(--soft)', borderRadius: 4 }}><div style={{ width: `${pct}%`, height: '100%', background: 'var(--primary)', borderRadius: 4 }} /></div>
                <b style={{ width: 40, textAlign: 'right' }}>{pct}%</b>
              </div>
            ))}
          </div>
        )}
        {tab === 'praktik' && (
          <div className="stack">
            <p>Contoh sekolah dengan profil serupa yang naik kategori:</p>
            <ul className="bullets">
              <li>SMP Negeri 5 Teladan – program numerasi berbasis proyek</li>
              <li>SMP Negeri 9 Mandiri – komunitas belajar guru</li>
            </ul>
            <p className="note muted" style={{ fontSize: 12 }}>Contoh ilustratif, belum terhubung ke data praktik baik sungguhan.</p>
          </div>
        )}
      </div>
    </AppShell>
  );
}
