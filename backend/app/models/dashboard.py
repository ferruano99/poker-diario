from datetime import date

from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, String, UniqueConstraint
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


class WeeklyBlock(Base):
    """Franja de la agenda semanal del Dashboard — `db.cal[wk][day][]` del legacy.

    La agrupación por semana del legacy es solo de UI (semana = lunes de `fecha`);
    aquí se aplana esa clave y solo se guarda `fecha`. Cada bloque es una franja
    con texto (ej. "20:00-22:00 volumen") y un tick `done`.
    """

    __tablename__ = "weekly_blocks"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    fecha: Mapped[date] = mapped_column(Date, index=True)
    texto: Mapped[str] = mapped_column(String(500))
    done: Mapped[bool] = mapped_column(Boolean, default=False)


class RestDay(Base):
    """Día marcado como descanso en la agenda — `db.descanso[day]` del legacy.

    Campo separado de `cal` (aunque comparten widget): activo oculta los bloques
    de ese día. Único por (user_id, fecha).
    """

    __tablename__ = "rest_days"
    __table_args__ = (
        UniqueConstraint("user_id", "fecha", name="uq_rest_day_user_fecha"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    fecha: Mapped[date] = mapped_column(Date, index=True)
