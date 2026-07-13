from datetime import date

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.routine import HabitTemplate, HabitTipo, SessionHabit, SessionHabitTipo
from app.models.routine import Session as SessionModel
from app.models.user import User
from app.schemas.routine import TemplateIn


# ── Plantilla ──
def get_template_items(db: Session, user: User) -> list[HabitTemplate]:
    """Ítems de plantilla activos del usuario, ordenados por tipo y orden."""
    return list(
        db.scalars(
            select(HabitTemplate)
            .where(HabitTemplate.user_id == user.id, HabitTemplate.activo.is_(True))
            .order_by(HabitTemplate.tipo, HabitTemplate.orden, HabitTemplate.id)
        ).all()
    )


def replace_template(db: Session, user: User, data: TemplateIn) -> list[HabitTemplate]:
    """Reemplaza la plantilla completa del usuario. No hace commit."""
    db.execute(delete(HabitTemplate).where(HabitTemplate.user_id == user.id))
    items: list[HabitTemplate] = []
    for tipo, habits in ((HabitTipo.mental, data.mental), (HabitTipo.estudio, data.estudio)):
        for orden, habit in enumerate(habits):
            item = HabitTemplate(
                user_id=user.id, tipo=tipo, texto=habit.texto, orden=orden
            )
            db.add(item)
            items.append(item)
    db.flush()
    return items


# ── Sesiones ──
def _seed_habits_from_template(db: Session, user: User, session: SessionModel) -> None:
    for item in get_template_items(db, user):
        db.add(
            SessionHabit(
                session=session,
                tipo=SessionHabitTipo(item.tipo.value),
                texto=item.texto,
                done=False,
                orden=item.orden,
            )
        )


def _new_session(db: Session, user: User, fecha: date, indice: int) -> SessionModel:
    session = SessionModel(user_id=user.id, fecha=fecha, indice=indice)
    db.add(session)
    _seed_habits_from_template(db, user, session)
    db.flush()
    return session


def get_day_sessions(db: Session, user: User, fecha: date) -> list[SessionModel]:
    """Sesiones del día. Si no hay ninguna, crea la primera (como el legacy)."""
    sessions = list(
        db.scalars(
            select(SessionModel)
            .where(SessionModel.user_id == user.id, SessionModel.fecha == fecha)
            .order_by(SessionModel.indice)
        ).all()
    )
    if not sessions:
        sessions = [_new_session(db, user, fecha, indice=0)]
    return sessions


def create_session(db: Session, user: User, fecha: date) -> SessionModel:
    """Añade una sesión más al día, con el siguiente índice libre."""
    max_idx = db.scalar(
        select(func.max(SessionModel.indice)).where(
            SessionModel.user_id == user.id, SessionModel.fecha == fecha
        )
    )
    next_idx = 0 if max_idx is None else max_idx + 1
    return _new_session(db, user, fecha, indice=next_idx)


def get_owned_session(db: Session, user: User, session_id: int) -> SessionModel | None:
    session = db.get(SessionModel, session_id)
    if session is None or session.user_id != user.id:
        return None
    return session


def update_session(db: Session, session: SessionModel, *, saved: bool | None) -> SessionModel:
    if saved is not None:
        session.saved = saved
    db.flush()
    return session


def delete_session(db: Session, session: SessionModel) -> bool:
    """Borra la sesión salvo que sea la única del día. Devuelve si se borró."""
    count = (
        db.scalar(
            select(func.count())
            .select_from(SessionModel)
            .where(
                SessionModel.user_id == session.user_id,
                SessionModel.fecha == session.fecha,
            )
        )
        or 0
    )
    if count <= 1:
        return False
    db.delete(session)
    db.flush()
    return True


# ── Hábitos ──
def add_habit(
    db: Session, session: SessionModel, *, tipo: HabitTipo, texto: str
) -> SessionHabit:
    habit_tipo = SessionHabitTipo(tipo.value)
    max_orden = db.scalar(
        select(func.max(SessionHabit.orden)).where(
            SessionHabit.session_id == session.id, SessionHabit.tipo == habit_tipo
        )
    )
    orden = 0 if max_orden is None else max_orden + 1
    habit = SessionHabit(
        session_id=session.id, tipo=habit_tipo, texto=texto, done=False, orden=orden
    )
    db.add(habit)
    db.flush()
    return habit


def get_owned_habit(
    db: Session, user: User, session_id: int, habit_id: int
) -> SessionHabit | None:
    habit = db.get(SessionHabit, habit_id)
    if habit is None or habit.session_id != session_id:
        return None
    if get_owned_session(db, user, session_id) is None:
        return None
    return habit


def set_habit_done(db: Session, habit: SessionHabit, done: bool) -> SessionHabit:
    habit.done = done
    db.flush()
    return habit


def delete_habit(db: Session, habit: SessionHabit) -> None:
    db.delete(habit)
    db.flush()
