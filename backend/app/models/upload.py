import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class UploadStaging(Base):
    """Hasil /uploads/validate, berumur singkat (default 30 menit). Baris valid disimpan
    sebagai JSON di `rows` dan baru benar-benar ditulis ke student_records saat /commit."""

    __tablename__ = "upload_stagings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mode: Mapped[str] = mapped_column(String(10), nullable=False)  # tambah | ganti
    source_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    rows: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)  # baris valid, siap ditulis
    rejections: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    existing_rows_replaced: Mapped[int] = mapped_column(Integer, default=0)

    # versi data sekolah saat validasi dijalankan; dipakai /commit untuk mendeteksi
    # perubahan data (duplikat baru) sejak pemeriksaan -> 409 data_changed.
    school_data_version: Mapped[int] = mapped_column(Integer, nullable=False)

    committed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    school: Mapped["School"] = relationship()


class UploadLog(Base):
    """Riwayat unggahan (tambah/ganti) dan penghapusan (hapus) data siswa."""

    __tablename__ = "upload_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mode: Mapped[str] = mapped_column(String(10), nullable=False)  # tambah | ganti | hapus
    rows_added: Mapped[int] = mapped_column(Integer, default=0)
    rows_rejected: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
