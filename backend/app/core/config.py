from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from pydantic_settings import BaseSettings, SettingsConfigDict

# Path dihitung dari lokasi file ini, jadi tidak bergantung pada folder
# tempat uvicorn dijalankan.
BASE_DIR = Path(__file__).resolve().parents[2]  # folder backend/


class Settings(BaseSettings):
    app_name: str = "API Forecasting NUM dan LIT Sekolah SMA"
    app_version: str = "1.0.0"
    api_v1_prefix: str = "/api/v1"

    models_dir: str = str(BASE_DIR / "ml_models")
    default_model_id: str = "E_sel"   # model yang disarankan: RMSE validasi terbaik di notebook

    cors_origins: list[str] = [
        "http://localhost:5173",   # Vite
        "http://localhost:5174",   # Vite (port cadangan bila 5173 terpakai)
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://localhost:3000",
    ]

    # Neon Postgres. asyncpg butuh skema "postgresql+asyncpg://", bukan "postgresql://".
    database_url: str = "postgresql+asyncpg://user:pass@localhost/db"

    jwt_secret: str = "change-me-in-.env"   # JWT_SECRET di .env, wajib diganti saat deploy
    jwt_algorithm: str = "HS256"
    access_token_expire_seconds: int = 60 * 60 * 8  # 8 jam

    upload_validation_ttl_seconds: int = 30 * 60  # upload_id berlaku 30 menit

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")   # abaikan baris .env yang tidak dikenal

    @property
    def sqlalchemy_database_url(self) -> str:
        """URL untuk asyncpg: paksa driver +asyncpg dan buang query param
        (sslmode, channel_binding) yang dipahami psql/libpq tapi tidak oleh asyncpg.
        SSL tetap diaktifkan lewat connect_args di db/session.py."""
        url = self.database_url
        if url.startswith("postgresql://"):
            url = "postgresql+asyncpg://" + url[len("postgresql://"):]
        parts = urlsplit(url)
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


settings = Settings()
