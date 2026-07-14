import enum
from datetime import date

from sqlalchemy import (
    Boolean,
    Date,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, pg_enum


class HabitTipo(enum.StrEnum):
    mental = "mental"
    estudio = "estudio"


class SessionHabitTipo(enum.StrEnum):
    mental = "mental"
    estudio = "estudio"
    cool_extra = "cool_extra"


class HabitTemplate(Base):
    """Plantilla de hábitos del usuario; se copia a cada sesión nueva (spec §4)."""

    __tablename__ = "habit_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    tipo: Mapped[HabitTipo] = mapped_column(pg_enum(HabitTipo, "habit_tipo"))
    texto: Mapped[str] = mapped_column(String(500))
    orden: Mapped[int] = mapped_column(Integer, default=0)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Session(Base):
    """Una sesión de rutina (varias por día, distinguidas por `indice`)."""

    __tablename__ = "sessions"
    __table_args__ = (
        UniqueConstraint("user_id", "fecha", "indice", name="uq_session_day_index"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    fecha: Mapped[date] = mapped_column(Date, index=True)
    indice: Mapped[int] = mapped_column(Integer, default=0)
    saved: Mapped[bool] = mapped_column(Boolean, default=False)
    cool_saved: Mapped[bool] = mapped_column(Boolean, default=False)

    habits: Mapped[list["SessionHabit"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="SessionHabit.orden, SessionHabit.id",
    )
    cooldown: Mapped["Cooldown | None"] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        uselist=False,
    )


class SessionHabit(Base):
    """Hábito concreto dentro de una sesión (copiado de la plantilla o añadido a mano)."""

    __tablename__ = "session_habits"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), index=True
    )
    tipo: Mapped[SessionHabitTipo] = mapped_column(
        pg_enum(SessionHabitTipo, "session_habit_tipo")
    )
    texto: Mapped[str] = mapped_column(String(500))
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    orden: Mapped[int] = mapped_column(Integer, default=0)

    session: Mapped[Session] = relationship(back_populates="habits")


class Cooldown(Base):
    """Reflexión de cierre de una sesión (1:1 con `sessions`)."""

    __tablename__ = "cooldowns"

    session_id: Mapped[int] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), primary_key=True
    )
    rating: Mapped[int | None] = mapped_column(Integer, default=None)  # calidad, 1-10
    energy: Mapped[int | None] = mapped_column(Integer, default=None)  # energía, 1-10
    bien: Mapped[str] = mapped_column(Text, default="")
    error: Mapped[str] = mapped_column(Text, default="")
    manana: Mapped[str] = mapped_column(Text, default="")

    session: Mapped[Session] = relationship(back_populates="cooldown")
