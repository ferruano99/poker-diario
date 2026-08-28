import enum
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, pg_enum


class NoteSource(enum.StrEnum):
    manual = "manual"
    docx_import = "docx_import"
    trello_import = "trello_import"


class Note(Base):
    """Apunte de póker (módulo Apuntes, spec §4).

    `external_ref` guarda el id de tarjeta de Trello para deduplicar reimports
    (idempotencia del slice 9). `source` distingue el origen del apunte.
    """

    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    titulo: Mapped[str] = mapped_column(String(500))
    contenido_md: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    source: Mapped[NoteSource] = mapped_column(
        pg_enum(NoteSource, "note_source"), default=NoteSource.manual
    )
    external_ref: Mapped[str | None] = mapped_column(String(100), default=None, index=True)

    tags: Mapped[list["NoteTag"]] = relationship(
        back_populates="note",
        cascade="all, delete-orphan",
        order_by="NoteTag.tag",
    )


class NoteTag(Base):
    """Tag normalizado de un apunte. Clave compuesta: un tag no se repite en un apunte."""

    __tablename__ = "note_tags"

    note_id: Mapped[int] = mapped_column(
        ForeignKey("notes.id", ondelete="CASCADE"), primary_key=True
    )
    tag: Mapped[str] = mapped_column(String(100), primary_key=True)

    note: Mapped[Note] = relationship(back_populates="tags")
