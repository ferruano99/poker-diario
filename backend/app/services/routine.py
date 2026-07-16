from datetime import date, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.mejora import Mejora
from app.models.routine import (
    Cooldown,
    HabitTemplate,
    HabitTipo,
    SessionHabit,
    SessionHabitTipo,
)
from app.models.routine import Session as SessionModel
from app.models.user import User
from app.schemas.routine import CooldownIn, TemplateIn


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


def get_history_days(
    db: Session, user: User, *, date_from: date | None, date_to: date | None
) -> list[tuple[date, list[SessionModel]]]:
    """Días con alguna sesión guardada (warmup o cooldown), más recientes primero.

    Como renderHistDias() del legacy: solo días con `saved` o `cool_saved`;
    cada día trae sus sesiones completas (hábitos + cooldown incluidos).
    """
    stmt = select(SessionModel).where(
        SessionModel.user_id == user.id,
        (SessionModel.saved.is_(True)) | (SessionModel.cool_saved.is_(True)),
    )
    if date_from is not None:
        stmt = stmt.where(SessionModel.fecha >= date_from)
    if date_to is not None:
        stmt = stmt.where(SessionModel.fecha <= date_to)
    sessions = db.scalars(stmt.order_by(SessionModel.fecha, SessionModel.indice)).all()

    by_day: dict[date, list[SessionModel]] = {}
    for session in sessions:
        by_day.setdefault(session.fecha, []).append(session)
    return sorted(by_day.items(), key=lambda kv: kv[0], reverse=True)


def list_all_sessions(db: Session, user: User) -> list[SessionModel]:
    """Todas las sesiones del usuario, guardadas o no — para el backup de /me/export."""
    return list(
        db.scalars(
            select(SessionModel)
            .where(SessionModel.user_id == user.id)
            .order_by(SessionModel.fecha, SessionModel.indice)
        ).all()
    )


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


def _update_streak(user: User, fecha: date) -> None:
    """Replica saveWarm() del legacy, pero para la fecha de la sesión guardada.

    Reasigna `user.settings` entero (en vez de mutar el dict in-place) para que
    SQLAlchemy detecte el cambio en la columna JSONB.
    """
    fecha_str = fecha.isoformat()
    yesterday_str = (fecha - timedelta(days=1)).isoformat()
    settings = dict(user.settings)
    last_streak = settings.get("last_streak")
    streak = settings.get("streak", 0)
    if last_streak == yesterday_str or last_streak == fecha_str:
        if last_streak != fecha_str:
            streak += 1
    else:
        streak = 1
    settings["last_streak"] = fecha_str
    settings["streak"] = streak
    user.settings = settings


def update_session(
    db: Session, user: User, session: SessionModel, *, saved: bool | None
) -> SessionModel:
    if saved is not None:
        session.saved = saved
        if saved:
            _update_streak(user, session.fecha)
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
    db: Session, session: SessionModel, *, tipo: SessionHabitTipo, texto: str
) -> SessionHabit:
    max_orden = db.scalar(
        select(func.max(SessionHabit.orden)).where(
            SessionHabit.session_id == session.id, SessionHabit.tipo == tipo
        )
    )
    orden = 0 if max_orden is None else max_orden + 1
    habit = SessionHabit(
        session_id=session.id, tipo=tipo, texto=texto, done=False, orden=orden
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


# ── Cooldown ──
def _cooldown_source_key(session: SessionModel) -> str:
    return f"cooldown:{session.id}"


def _sync_cooldown_mejora(
    db: Session, user: User, session: SessionModel, error_text: str
) -> None:
    """Genera/actualiza la mejora derivada del error del cooldown (idempotente).

    Como el legacy: solo con texto de error se crea o actualiza; deduplicada por
    source_key para que re-guardar el cooldown no duplique. Si el error queda
    vacío, no se toca ninguna mejora existente.
    """
    text = error_text.strip()
    if not text:
        return
    source_key = _cooldown_source_key(session)
    existing = db.scalar(
        select(Mejora).where(
            Mejora.user_id == user.id, Mejora.source_key == source_key
        )
    )
    if existing is None:
        db.add(
            Mejora(
                user_id=user.id,
                texto=text,
                fecha=session.fecha,
                archived=False,
                from_cooldown=True,
                source_key=source_key,
            )
        )
    else:
        existing.texto = text


def put_cooldown(
    db: Session, user: User, session: SessionModel, data: CooldownIn
) -> Cooldown:
    """Guarda la reflexión de cierre (upsert), marca cool_saved y genera mejora."""
    cooldown = session.cooldown
    if cooldown is None:
        cooldown = Cooldown(session_id=session.id)
        session.cooldown = cooldown
    cooldown.rating = data.rating
    cooldown.energy = data.energy
    cooldown.bien = data.bien
    cooldown.error = data.error
    cooldown.manana = data.manana
    session.cool_saved = True
    _sync_cooldown_mejora(db, user, session, data.error)
    db.flush()
    return cooldown
