from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _empty_to_none(v: Any) -> Any:
    """`''` → None.

    El legacy guarda estos campos como `input.value`, así que un objetivo sin
    rellenar llega como cadena vacía, no como null (ver `mis-datos.json`).
    """
    if isinstance(v, str) and v.strip() == "":
        return None
    return v


OptFloat = Annotated[float | None, BeforeValidator(_empty_to_none)]
OptInt = Annotated[int | None, BeforeValidator(_empty_to_none)]


class MonthItem(BaseModel):
    """Un topic o un objetivo de rutina del mes: texto + tick."""

    texto: str = Field(min_length=1, max_length=500)
    done: bool = False


class MonthReview(BaseModel):
    """Revisión del mes. El legacy permite varias por mes (`revisiones[]`)."""

    fecha: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    bien: str = Field(default="", max_length=5000)
    fallo: str = Field(default="", max_length=5000)
    ajuste: str = Field(default="", max_length=5000)
    celebrar: str = Field(default="", max_length=5000)


class MonthData(BaseModel):
    """Contenido de `month_goals.datos` — el objeto `mes` del legacy.

    Tolerante a claves ausentes a propósito: los exports reales del legacy son
    anteriores a `manos_obj` y no lo traen. Todo campo tiene default.
    """

    model_config = ConfigDict(extra="ignore")

    hvol: OptFloat = None  # horas de volumen objetivo
    hest: OptFloat = None  # horas de estudio objetivo
    hvol_real: OptFloat = None
    hest_real: OptFloat = None
    manos_obj: OptInt = None
    topics: list[MonthItem] = []
    rutina: list[MonthItem] = []
    saved: bool = False
    revisiones: list[MonthReview] = []


class MonthOut(BaseModel):
    """Un mes con su clave. `datos` sale ya normalizado por `MonthData`."""

    mes: str
    datos: MonthData
