export default function AuthHero() {
  return (
    <section className="auth-hero">
      <div className="brand" style={{ color: '#fff', fontSize: 20 }}><img className="logo" src="/logo.png" alt="" width="40" height="40" />EduCast</div>
      <div className="stack" style={{ gap: 20, maxWidth: 480 }}>
        <h1>Prediksi literasi dan numerasi sekolah dengan data dan AI.</h1>
        <p>
          EduCast membantu sekolah memantau tren Rapor Pendidikan dan menjalankan forecasting tahun
          berikutnya, serta membantu Kemendikbud memantau capaian nasional dan wilayah.
        </p>
      </div>
    </section>
  );
}
