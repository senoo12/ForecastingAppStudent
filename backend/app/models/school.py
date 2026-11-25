import uuid

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Province(Base):
    __tablename__ = "provinces"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)


class School(Base):
    __tablename__ = "schools"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    npsn: Mapped[str] = mapped_column(String(8), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    jenjang: Mapped[str | None] = mapped_column(String(10), nullable=True)  # ma/paket c/pps ulya/sma/smag.k/smak/smk/smtk/smagk
    status: Mapped[str | None] = mapped_column(String(10), nullable=True)  # negeri/swasta
    province_id: Mapped[int | None] = mapped_column(ForeignKey("provinces.id"), nullable=True)
    region: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # dinaikkan tiap kali data siswa sekolah ini berubah (unggah/hapus), dipakai untuk
    # menandai forecast yang sudah kedaluwarsa (`stale`) tanpa menyimpan salinan data.
    data_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    province: Mapped["Province | None"] = relationship()
    owner_user: Mapped["User | None"] = relationship(back_populates="school", uselist=False)
