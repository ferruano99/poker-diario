from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class DirectionItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    texto: str
    porque: str
    fecha_objetivo: date | None
    fecha: date


class DirectionItemIn(BaseModel):
    texto: str = Field(min_length=1, max_length=500)
    porque: str = Field(default="", max_length=5000)
    fecha_objetivo: date | None = None


class DirectionOut(BaseModel):
    """Direcciones + el porqué global del usuario (`users.settings['dir_porque']`)."""

    items: list[DirectionItemOut]
    porque: str


class DirectionSaveIn(BaseModel):
    """Guardar el porqué global. Como saveDirs() del legacy, también toma un
    snapshot: alimenta la pestaña Dirección del Historial."""

    porque: str = Field(default="", max_length=5000)


class DirectionSnapshotItem(BaseModel):
    """Copia congelada de una dirección dentro de un snapshot (sin id/orden:
    esos son de la fila viva, no tienen sentido en una foto)."""

    texto: str
    porque: str
    fecha_objetivo: date | None
    fecha: date


class DirectionSnapshotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    fecha: date
    items: list[DirectionSnapshotItem]
    porque: str
