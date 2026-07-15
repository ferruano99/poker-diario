from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class Pt4DayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    fecha: date
    horas: float
    manos: int


class Pt4ImportIn(BaseModel):
    """Contenido del CSV de PT4 leído como texto (igual que readAsText del legacy)."""

    content: str


class Pt4ImportOut(BaseModel):
    imported_days: int


class EstudioHorasIn(BaseModel):
    """`horas=None` (o negativo) borra el dato del día, como el legacy."""

    horas: float | None = Field(default=None)


class EstudioHorasOut(BaseModel):
    fecha: date
    horas: float | None
