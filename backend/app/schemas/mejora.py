from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class MejoraOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    texto: str
    fecha: date
    archived: bool
    from_cooldown: bool


class MejoraIn(BaseModel):
    """Mejora añadida a mano desde el Dashboard.

    `fecha` la manda el cliente (su día local); sin ella el servidor usaría su
    propio hoy, que puede ser otro día según la zona horaria.
    """

    texto: str = Field(min_length=1, max_length=1000)
    fecha: date | None = None


class MejoraPatch(BaseModel):
    """Único campo mutable: archivar (el ✓ del legacy) o desarchivar."""

    archived: bool
