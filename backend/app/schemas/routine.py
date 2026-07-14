from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.models.routine import SessionHabitTipo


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


class CooldownOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rating: int | None
    energy: int | None
    bien: str
    error: str
    manana: str


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fecha: date
    indice: int
    saved: bool
    cool_saved: bool
    habits: list[HabitOut]
    cooldown: CooldownOut | None = None


class HabitCreate(BaseModel):
    tipo: SessionHabitTipo
    texto: str = Field(min_length=1, max_length=500)


class HabitPatch(BaseModel):
    done: bool


class SessionPatch(BaseModel):
    """Campos mutables de la sesión. Solo se aplican los enviados."""

    saved: bool | None = None


class CooldownIn(BaseModel):
    """Reflexión de cierre; guardar marca la sesión como cool_saved."""

    rating: int | None = Field(default=None, ge=1, le=10)
    energy: int | None = Field(default=None, ge=1, le=10)
    bien: str = Field(default="", max_length=5000)
    error: str = Field(default="", max_length=5000)
    manana: str = Field(default="", max_length=5000)


# ── Historial (GET /history) ──
class HistoryDayOut(BaseModel):
    fecha: date
    sessions: list[SessionOut]
