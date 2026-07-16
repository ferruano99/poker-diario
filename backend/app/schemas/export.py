from datetime import datetime

from pydantic import BaseModel

from app.schemas.dashboard import EstudioHorasOut, Pt4DayOut
from app.schemas.direction import DirectionOut, DirectionSnapshotOut
from app.schemas.mejora import MejoraOut
from app.schemas.month import MonthOut
from app.schemas.motivational import MotivationalPhraseOut
from app.schemas.routine import SessionOut, TemplateOut
from app.schemas.settings import UserSettingsOut


class ExportOut(BaseModel):
    """Backup completo del usuario — GET /me/export.

    Espejo de `exportData()` del legacy pero con la forma del esquema nuevo,
    no la de `defaultDB()`: no es el formato de entrada de POST /import/legacy
    (slice 7), es una copia de seguridad para el propio usuario.
    """

    exported_at: datetime
    template: TemplateOut
    sessions: list[SessionOut]
    months: list[MonthOut]
    direction: DirectionOut
    direction_snapshots: list[DirectionSnapshotOut]
    mejoras: list[MejoraOut]
    motivational_phrases: list[MotivationalPhraseOut]
    pt4: list[Pt4DayOut]
    estudio_horas: list[EstudioHorasOut]
    settings: UserSettingsOut
