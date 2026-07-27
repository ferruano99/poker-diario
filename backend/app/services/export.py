from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.routine import HabitTipo
from app.models.user import User
from app.schemas.dashboard import EstudioHorasOut, Pt4DayOut
from app.schemas.direction import DirectionItemOut, DirectionOut, DirectionSnapshotOut
from app.schemas.export import ExportOut
from app.schemas.mejora import MejoraOut
from app.schemas.month import MonthData, MonthOut
from app.schemas.motivational import MotivationalPhraseOut
from app.schemas.routine import SessionOut, TemplateHabitOut, TemplateOut
from app.services import dashboard as dashboard_svc
from app.services import direction as direction_svc
from app.services import mejora as mejora_svc
from app.services import month as month_svc
from app.services import motivational as motivational_svc
from app.services import routine as routine_svc
from app.services import settings as settings_svc


def build_export(db: Session, user: User) -> ExportOut:
    """Reúne todos los datos del usuario en un único backup — GET /me/export."""
    template = TemplateOut()
    for item in routine_svc.get_template_items(db, user):
        target = template.mental if item.tipo is HabitTipo.mental else template.estudio
        target.append(TemplateHabitOut.model_validate(item))

    items = direction_svc.list_items(db, user)

    return ExportOut(
        exported_at=datetime.now(UTC),
        template=template,
        sessions=[SessionOut.model_validate(s) for s in routine_svc.list_all_sessions(db, user)],
        months=[
            MonthOut(mes=g.mes, datos=MonthData.model_validate(g.datos))
            for g in month_svc.list_months(db, user)
        ],
        direction=DirectionOut(
            items=[DirectionItemOut.model_validate(i) for i in items],
            porque=direction_svc.get_dir_porque(user),
        ),
        direction_snapshots=[
            DirectionSnapshotOut.model_validate(s) for s in direction_svc.list_snapshots(db, user)
        ],
        mejoras=[MejoraOut.model_validate(m) for m in mejora_svc.list_mejoras(db, user)],
        motivational_phrases=[
            MotivationalPhraseOut.model_validate(p)
            for p in motivational_svc.list_phrases(db, user)
        ],
        pt4=[
            Pt4DayOut.model_validate(p)
            for p in dashboard_svc.list_pt4(db, user, date_from=None, date_to=None)
        ],
        estudio_horas=[
            EstudioHorasOut(fecha=e.fecha, horas=e.horas)
            for e in dashboard_svc.list_estudio_horas(db, user, date_from=None, date_to=None)
        ],
        settings=settings_svc.read_settings(user),
    )
