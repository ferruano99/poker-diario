from typing import Any

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class MonthGoal(Base):
    """Objetivos de un mes — `db.mes['YYYY-MM']` del legacy (spec §4).

    `datos` guarda el objeto entero del legacy (horas objetivo/reales, manos,
    topics, rutina, revisiones). Se valida al entrar con `MonthData`
    (`app/schemas/month.py`) y en BD vive como JSONB: la forma la fija el
    schema, no una migración por cada campo nuevo de la vista Mes.
    """

    __tablename__ = "month_goals"
    __table_args__ = (UniqueConstraint("user_id", "mes", name="uq_month_goal_user_mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    mes: Mapped[str] = mapped_column(String(7), index=True)  # 'YYYY-MM'
    datos: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
