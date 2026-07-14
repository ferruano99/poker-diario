from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Mejora(Base):
    """Cosa a mejorar. Puede generarse desde el cooldown (from_cooldown=True).

    El CRUD y la vista viven en el slice 6; el slice 4 solo la escribe al
    guardar un cooldown. `source_key` deduplica la mejora generada por una
    misma sesión (idempotencia: re-guardar el cooldown no crea duplicados).
    """

    __tablename__ = "mejoras"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    texto: Mapped[str] = mapped_column(Text)
    fecha: Mapped[date] = mapped_column(Date)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    from_cooldown: Mapped[bool] = mapped_column(Boolean, default=False)
    source_key: Mapped[str | None] = mapped_column(String(100), default=None, index=True)
