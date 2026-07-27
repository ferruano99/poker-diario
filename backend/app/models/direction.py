from datetime import date
from typing import Any

from sqlalchemy import Date, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class DirectionItem(Base):
    """Una dirección del usuario — `db.dirs.items[]` del legacy (spec §4).

    No tiene `done` a propósito: la dirección marca hacia dónde vas y no se
    completa con un tick. El `porque` global del usuario (`db.dirs.porqué`) vive
    en `users.settings['dir_porque']`; el de aquí es el de cada dirección.
    """

    __tablename__ = "direction_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    texto: Mapped[str] = mapped_column(String(500))
    porque: Mapped[str] = mapped_column(Text, default="")
    fecha_objetivo: Mapped[date | None] = mapped_column(Date, default=None)
    fecha: Mapped[date] = mapped_column(Date)  # fecha de alta
    orden: Mapped[int] = mapped_column(Integer, default=0)


class DirectionSnapshot(Base):
    """Foto de la dirección al guardarla — `db.dirs.snapshots[]` del legacy.

    Alimenta la pestaña Dirección del Historial. `items` es una copia
    congelada (texto + porque de cada dirección), no una FK: el snapshot debe
    sobrevivir al borrado de las direcciones que retrata.
    """

    __tablename__ = "direction_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    fecha: Mapped[date] = mapped_column(Date, index=True)
    items: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    porque: Mapped[str] = mapped_column(Text, default="")
