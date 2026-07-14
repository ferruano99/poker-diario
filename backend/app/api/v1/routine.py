from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import DbSession, require_feature
from app.models.routine import Cooldown, HabitTemplate, HabitTipo, SessionHabit
from app.models.routine import Session as SessionModel
from app.models.user import User
from app.schemas.routine import (
    CooldownIn,
    CooldownOut,
    HabitCreate,
    HabitOut,
    HabitPatch,
    HistoryDayOut,
    SessionOut,
    SessionPatch,
    TemplateHabitOut,
    TemplateIn,
    TemplateOut,
)
from app.services import routine as svc

router = APIRouter(tags=["routine"])

# Toda la rutina (warmup/cooldown) exige la feature "rutina" desde el día 1.
RoutineUser = Annotated[User, Depends(require_feature("rutina"))]

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontrado")


def _to_template_out(items: list[HabitTemplate]) -> TemplateOut:
    out = TemplateOut()
    for item in items:
        target = out.mental if item.tipo is HabitTipo.mental else out.estudio
        target.append(TemplateHabitOut.model_validate(item))
    return out


# ── Plantilla ──
@router.get("/templates", response_model=TemplateOut)
def get_templates(user: RoutineUser, db: DbSession) -> TemplateOut:
    return _to_template_out(svc.get_template_items(db, user))


@router.put("/templates", response_model=TemplateOut)
def put_templates(data: TemplateIn, user: RoutineUser, db: DbSession) -> TemplateOut:
    items = svc.replace_template(db, user, data)
    db.commit()
    return _to_template_out(items)


# ── Sesiones ──
@router.get("/days/{fecha}/sessions", response_model=list[SessionOut])
def get_day_sessions(fecha: date, user: RoutineUser, db: DbSession) -> list[SessionOut]:
    sessions = svc.get_day_sessions(db, user, fecha)
    db.commit()  # get_day_sessions crea la primera sesión del día si no existía
    return [SessionOut.model_validate(s) for s in sessions]


@router.post(
    "/days/{fecha}/sessions",
    response_model=SessionOut,
    status_code=status.HTTP_201_CREATED,
)
def post_day_session(fecha: date, user: RoutineUser, db: DbSession) -> SessionOut:
    session = svc.create_session(db, user, fecha)
    db.commit()
    return SessionOut.model_validate(session)


def _owned_session_or_404(db: DbSession, user: User, session_id: int) -> SessionModel:
    session = svc.get_owned_session(db, user, session_id)
    if session is None:
        raise _NOT_FOUND
    return session


@router.patch("/sessions/{session_id}", response_model=SessionOut)
def patch_session(
    session_id: int, data: SessionPatch, user: RoutineUser, db: DbSession
) -> SessionOut:
    session = _owned_session_or_404(db, user, session_id)
    svc.update_session(db, user, session, saved=data.saved)
    db.commit()
    return SessionOut.model_validate(session)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, user: RoutineUser, db: DbSession) -> None:
    session = _owned_session_or_404(db, user, session_id)
    if not svc.delete_session(db, session):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes borrar la única sesión del día",
        )
    db.commit()


# ── Hábitos de la sesión ──
@router.post(
    "/sessions/{session_id}/habits",
    response_model=HabitOut,
    status_code=status.HTTP_201_CREATED,
)
def post_habit(
    session_id: int, data: HabitCreate, user: RoutineUser, db: DbSession
) -> SessionHabit:
    session = _owned_session_or_404(db, user, session_id)
    habit = svc.add_habit(db, session, tipo=data.tipo, texto=data.texto)
    db.commit()
    return habit


def _owned_habit_or_404(
    db: DbSession, user: User, session_id: int, habit_id: int
) -> SessionHabit:
    habit = svc.get_owned_habit(db, user, session_id, habit_id)
    if habit is None:
        raise _NOT_FOUND
    return habit


@router.patch("/sessions/{session_id}/habits/{habit_id}", response_model=HabitOut)
def patch_habit(
    session_id: int,
    habit_id: int,
    data: HabitPatch,
    user: RoutineUser,
    db: DbSession,
) -> SessionHabit:
    habit = _owned_habit_or_404(db, user, session_id, habit_id)
    svc.set_habit_done(db, habit, data.done)
    db.commit()
    return habit


@router.delete(
    "/sessions/{session_id}/habits/{habit_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_habit(
    session_id: int, habit_id: int, user: RoutineUser, db: DbSession
) -> None:
    habit = _owned_habit_or_404(db, user, session_id, habit_id)
    svc.delete_habit(db, habit)
    db.commit()


# ── Cooldown ──
@router.put("/sessions/{session_id}/cooldown", response_model=CooldownOut)
def put_cooldown(
    session_id: int, data: CooldownIn, user: RoutineUser, db: DbSession
) -> Cooldown:
    session = _owned_session_or_404(db, user, session_id)
    cooldown = svc.put_cooldown(db, user, session, data)
    db.commit()
    return cooldown


# ── Historial ──
@router.get("/history", response_model=list[HistoryDayOut])
def get_history(
    user: RoutineUser,
    db: DbSession,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
) -> list[HistoryDayOut]:
    days = svc.get_history_days(db, user, date_from=date_from, date_to=date_to)
    return [
        HistoryDayOut(fecha=fecha, sessions=[SessionOut.model_validate(s) for s in sessions])
        for fecha, sessions in days
    ]
