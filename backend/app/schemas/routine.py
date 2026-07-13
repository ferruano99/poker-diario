from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.models.routine import HabitTipo, SessionHabitTipo


# ── Plantilla (GET/PUT /templates) ──
class TemplateHabitIn(BaseModel):
    texto: str = Field(min_length=1, max_length=500)


class TemplateIn(BaseModel):
    """Reemplaza la plantilla completa del usuario."""

    mental: list[TemplateHabitIn] = []
    estudio: list[TemplateHabitIn] = []


class TemplateHabitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    texto: str
    orden: int


class TemplateOut(BaseModel):
    mental: list[TemplateHabitOut] = []
    estudio: list[TemplateHabitOut] = []


# ── Sesiones y hábitos ──
class HabitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tipo: SessionHabitTipo
    texto: str
    done: bool
    orden: int


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fecha: date
    indice: int
    saved: bool
    cool_saved: bool
    habits: list[HabitOut]


class HabitCreate(BaseModel):
    tipo: HabitTipo
    texto: str = Field(min_length=1, max_length=500)


class HabitPatch(BaseModel):
    done: bool


class SessionPatch(BaseModel):
    """Campos mutables de la sesión. Solo se aplican los enviados."""

    saved: bool | None = None
