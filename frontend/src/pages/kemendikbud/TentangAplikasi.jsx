import { useEffect } from 'react';
import AppShell from '../../components/shell/AppShell.jsx';

export default function TentangAplikasi() {
  useEffect(() => { document.title = 'Tentang Aplikasi · EduCast'; }, []);
  return (
    <AppShell nav="k-tentang">
      <h1>Tentang Aplikasi</h1>
      <p className="lead">EduCast: sistem peringatan dini untuk sekolah yang lebih baik.</p>
      <div className="card">
        <p>
          Terdapat dua peran: <b>Kemendikbud</b> untuk memantau capaian nasional dan wilayah, serta <b>Sekolah</b> untuk
          mengunggah data rapor dan melihat forecasting sekolah sendiri. Hasil prediksi berupa kisaran dan bukan kepastian.
        </p>
      </div>
    </AppShell>
  );
}
