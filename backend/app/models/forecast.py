import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class ForecastRun(Base):
    __tablename__ = "forecast_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scope: Mapped[str] = mapped_column(String(10), nullable=False)  # school | national | schools
    model_id: Mapped[int] = mapped_column(ForeignKey("forecast_models.id"), nullable=False)

    # hanya terisi untuk scope=school: sekolah pemilik run ini (dipakai otorisasi).
    owner_school_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="SET NULL"), nullable=True
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    target_year: Mapped[int] = mapped_column(Integer, nullable=False)
    source_rows: Mapped[int | None] = mapped_column(Integer, nullable=True)
    warnings: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)

    # {school_id (str): data_version} saat run dibuat -> dibandingkan dengan versi
    # sekarang untuk menghitung field `stale`.
    data_versions: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    model: Mapped["ForecastModelMeta"] = relationship()
    results: Mapped[list["ForecastResult"]] = relationship(back_populates="run", cascade="all, delete-orphan")


class ForecastResult(Base):
    __tablename__ = "forecast_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("forecast_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    school_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="SET NULL"), nullable=True
    )
    label: Mapped[str] = mapped_column(String(255), nullable=False)

    last_year: Mapped[int] = mapped_column(Integer, nullable=False)
    target_year: Mapped[int] = mapped_column(Integer, nullable=False)

    lit_last: Mapped[float] = mapped_column(Float, nullable=False)
    lit_predicted: Mapped[float] = mapped_column(Float, nullable=False)
    lit_category: Mapped[str] = mapped_column(String(20), nullable=False)

    num_last: Mapped[float] = mapped_column(Float, nullable=False)
    num_predicted: Mapped[float] = mapped_column(Float, nullable=False)
    num_category: Mapped[str] = mapped_column(String(20), nullable=False)

    overall_category: Mapped[str] = mapped_column(String(20), nullable=False)
    trend: Mapped[str] = mapped_column(String(10), nullable=False)  # naik | turun
    focus_target: Mapped[str] = mapped_column(String(5), nullable=False)  # lit | num

    history: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)  # list[YearPoint]
    shap: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)  # {"lit": {...}, "num": {...}}
    feature_row: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)  # dipakai ulang oleh /shap

    run: Mapped["ForecastRun"] = relationship(back_populates="results")
