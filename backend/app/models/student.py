import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class StudentRecord(Base):
    """Satu baris data siswa untuk satu tahun. Kolom domain A/B/C/D/lain yang jumlahnya
    puluhan (lihat app/models/domain_columns.py) disimpan di `extra` (JSONB) alih-alih
    sebagai kolom tabel masing-masing, supaya menambah/mengganti kolom opsional
    (mis. EXTRA_AN) tidak perlu migrasi skema."""

    __tablename__ = "student_records"
    __table_args__ = (UniqueConstraint("school_id", "kd_siswa", name="uq_student_record_school_kd"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kd_siswa: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    tahun: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    lit: Mapped[float] = mapped_column(Float, nullable=False)
    num: Mapped[float] = mapped_column(Float, nullable=False)
    kd_sekolah: Mapped[str | None] = mapped_column(String(8), nullable=True)

    extra: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    school: Mapped["School"] = relationship()
