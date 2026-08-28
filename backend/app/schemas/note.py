from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.note import NoteSource


def _normalize_tags(tags: list[str]) -> list[str]:
    """Minúsculas, sin espacios sobrantes, sin vacíos, sin duplicados (orden estable)."""
    seen: dict[str, None] = {}
    for raw in tags:
        tag = raw.strip().lower()
        if tag:
            seen.setdefault(tag, None)
    return list(seen)


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    contenido_md: str
    created_at: datetime
    updated_at: datetime
    source: NoteSource
    external_ref: str | None
    tags: list[str]

    @field_validator("tags", mode="before")
    @classmethod
    def _tags_to_str(cls, v: object) -> object:
        # El ORM entrega objetos NoteTag; los aplanamos a strings.
        if isinstance(v, list):
            return [t.tag if hasattr(t, "tag") else t for t in v]
        return v


class NoteIn(BaseModel):
    titulo: str = Field(min_length=1, max_length=500)
    contenido_md: str = Field(default="", max_length=100_000)
    tags: list[str] = Field(default_factory=list)

    @field_validator("tags")
    @classmethod
    def _norm(cls, v: list[str]) -> list[str]:
        return _normalize_tags(v)


class NotePatch(BaseModel):
    """Actualización parcial. `tags` presente reemplaza el conjunto completo."""

    titulo: str | None = Field(default=None, min_length=1, max_length=500)
    contenido_md: str | None = Field(default=None, max_length=100_000)
    tags: list[str] | None = None

    @field_validator("tags")
    @classmethod
    def _norm(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else _normalize_tags(v)


class ImportPreviewNote(BaseModel):
    """Apunte propuesto por un import; el usuario lo confirma (o edita) antes de persistir."""

    titulo: str = Field(min_length=1, max_length=500)
    contenido_md: str = Field(default="", max_length=100_000)
    tags: list[str] = Field(default_factory=list)

    @field_validator("tags")
    @classmethod
    def _norm(cls, v: list[str]) -> list[str]:
        return _normalize_tags(v)


class ImportPreviewOut(BaseModel):
    notes: list[ImportPreviewNote]
    warnings: list[str] = Field(default_factory=list)


class ImportConfirmIn(BaseModel):
    notes: list[ImportPreviewNote]
