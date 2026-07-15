from datetime import date

from sqlalchemy import Date, Float, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Pt4Day(Base):
    """Horas jugadas y manos de un día, importadas del report CSV de PT4.

    Réplica de `db.pt4[fecha] = {horas, manos}` del legacy. Una fila por día
    (única por user+fecha); reimportar el mismo día reemplaza sus totales.
    """

    __tablename__ = "pt4"
    __table_args__ = (UniqueConstraint("user_id", "fecha", name="uq_pt4_user_fecha"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    fecha: Mapped[date] = mapped_column(Date, index=True)
    horas: Mapped[float] = mapped_column(Float, default=0.0)
    manos: Mapped[int] = mapped_column(Integer, default=0)


class EstudioHoras(Base):
    """Horas de estudio de un día (input manual del Dashboard, `db.estudio_horas`)."""

    __tablename__ = "estudio_horas"
    __table_args__ = (
        UniqueConstraint("user_id", "fecha", name="uq_estudio_horas_user_fecha"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    fecha: Mapped[date] = mapped_column(Date, index=True)
    horas: Mapped[float] = mapped_column(Float, default=0.0)
