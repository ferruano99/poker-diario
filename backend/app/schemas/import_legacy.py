"""Schemas del import legacy (`POST /import/legacy`, spec §11).

La entrada es el **volcado bruto del localStorage** de la app legacy: un objeto
donde `poker_diario_v2` es un *string* JSON con la estructura `defaultDB` (y donde
`poker_dark` guarda el modo oscuro). El string se parsea y valida contra `LegacyDB`;
las demás claves del localStorage (`ht_tasks`, `plog_*`, …) se ignoran.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict


class LegacyDB(BaseModel):
    """Contenido de `poker_diario_v2` (forma `defaultDB` + campos ad-hoc, spec §11).

    Todos los campos son opcionales con default: un export real puede no traer
    `descanso`, `estudio_horas` o `dirs.snapshots`. Los valores se tipan laxos
    (`Any`) a propósito y se normalizan defensivamente en el servicio, para no
    rechazar exports con formas antiguas.
    """

    model_config = ConfigDict(extra="ignore")

    template: dict[str, Any] = {}
    dias: dict[str, Any] = {}
    mes: dict[str, Any] = {}
    dirs: dict[str, Any] = {}
    mejoras: list[dict[str, Any]] = []
    pt4: dict[str, Any] = {}
    estudio_horas: dict[str, Any] = {}
    cal: dict[str, Any] = {}
    descanso: dict[str, Any] = {}
    frases: list[str] = []
    streak: int = 0
    lastStreak: str | None = None


class LegacyImportIn(BaseModel):
    """Volcado del localStorage. `poker_diario_v2` llega como string JSON."""

    model_config = ConfigDict(extra="ignore")

    poker_diario_v2: str
    poker_dark: str | None = None


class ImportSummary(BaseModel):
    """Conteos de filas presentes tras el import (sirven para verificar totales).

    Como el import es idempotente (upsert por claves naturales), reimportar el
    mismo volcado deja estos números idénticos.
    """

    dias: int = 0
    sessions: int = 0
    session_habits: int = 0
    cooldowns: int = 0
    months: int = 0
    mejoras: int = 0
    direction_items: int = 0
    direction_snapshots: int = 0
    pt4: int = 0
    estudio_horas: int = 0
    weekly_blocks: int = 0
    rest_days: int = 0
    frases: int = 0
