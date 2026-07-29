"""Import del localStorage legacy al esquema nuevo (spec §11, `POST /import/legacy`).

Idempotente **por usuario**: cada entidad se vuelca con *upsert* sobre una clave
natural que incluye `user_id`, de modo que reimportar el mismo volcado no duplica
ni pisa datos de otros usuarios. La entrada es el volcado bruto del localStorage
(`poker_diario_v2` como string JSON); lo parsea `parse_import`.
"""

import json
from datetime import date
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.dashboard import EstudioHoras, Pt4Day, RestDay, WeeklyBlock
from app.models.direction import DirectionItem, DirectionSnapshot
from app.models.mejora import Mejora
from app.models.month import MonthGoal
from app.models.motivational import MotivationalPhrase
from app.models.routine import (
    Cooldown,
    SessionHabit,
    SessionHabitTipo,
)
from app.models.routine import (
    Session as SessionModel,
)
from app.models.user import User
from app.schemas.import_legacy import ImportSummary, LegacyDB, LegacyImportIn


class InvalidLegacyDump(ValueError):
    """El volcado no trae `poker_diario_v2` válido (JSON parseable en objeto)."""


def parse_import(data: LegacyImportIn) -> tuple[LegacyDB, bool]:
    """Parsea `poker_diario_v2` (string JSON) → `(LegacyDB, dark_mode)`.

    Lanza `InvalidLegacyDump` si el string no es JSON o no es un objeto; el
    endpoint lo traduce a 422.
    """
    try:
        raw = json.loads(data.poker_diario_v2)
    except (json.JSONDecodeError, TypeError) as exc:
        raise InvalidLegacyDump("poker_diario_v2 no es JSON válido") from exc
    if not isinstance(raw, dict):
        raise InvalidLegacyDump("poker_diario_v2 no es un objeto")
    db = LegacyDB.model_validate(raw)
    dark_mode = (data.poker_dark or "").strip() in ("1", "true", "True")
    return db, dark_mode


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _import_sessions(db: Session, user: User, dias: dict[str, Any]) -> None:
    for fecha_str, day in dias.items():
        fecha = _parse_date(fecha_str)
        if fecha is None:
            continue
        # El legacy guarda un array de sesiones por día; toleramos también la
        # forma antigua (un único objeto) envolviéndola.
        sessions = day if isinstance(day, list) else [day]
        for indice, sess in enumerate(sessions):
            if not isinstance(sess, dict):
                continue
            session = db.scalar(
                select(SessionModel).where(
                    SessionModel.user_id == user.id,
                    SessionModel.fecha == fecha,
                    SessionModel.indice == indice,
                )
            )
            if session is None:
                session = SessionModel(user_id=user.id, fecha=fecha, indice=indice)
                db.add(session)
            session.saved = bool(sess.get("saved", False))
            session.cool_saved = bool(sess.get("coolSaved", False))
            db.flush()

            # Reemplaza los hábitos de la sesión (idempotente).
            db.execute(
                delete(SessionHabit).where(SessionHabit.session_id == session.id)
            )
            for tipo, key in (
                (SessionHabitTipo.mental, "mental"),
                (SessionHabitTipo.estudio, "estudio"),
            ):
                for orden, h in enumerate(_habits(sess.get(key))):
                    db.add(
                        SessionHabit(
                            session_id=session.id,
                            tipo=tipo,
                            texto=h["texto"],
                            done=h["done"],
                            orden=orden,
                        )
                    )
            raw_cool = sess.get("cool")
            cool: dict[str, Any] = raw_cool if isinstance(raw_cool, dict) else {}
            for orden, h in enumerate(_habits(cool.get("extra"))):
                db.add(
                    SessionHabit(
                        session_id=session.id,
                        tipo=SessionHabitTipo.cool_extra,
                        texto=h["texto"],
                        done=h["done"],
                        orden=orden,
                    )
                )
            _upsert_cooldown(db, session, cool)


def _habits(raw: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not isinstance(raw, list):
        return out
    for item in raw:
        if isinstance(item, dict) and isinstance(item.get("texto"), str):
            out.append({"texto": item["texto"], "done": bool(item.get("done", False))})
    return out


def _upsert_cooldown(db: Session, session: SessionModel, cool: dict[str, Any]) -> None:
    """Vuelca `cool` (rating/energy/bien/error/manana) al cooldown 1:1.

    A diferencia del guardado normal, NO genera una mejora desde `error`: las
    mejoras del cooldown ya vienen en el array `mejoras[]` del legacy, así que
    regenerarlas duplicaría.
    """
    rating = _as_int(cool.get("rating"))
    energy = _as_int(cool.get("energy"))
    bien = str(cool.get("bien") or "")
    error = str(cool.get("error") or "")
    manana = str(cool.get("manana") or "")
    if not any((rating, energy, bien, error, manana)):
        return
    cd = db.get(Cooldown, session.id)
    if cd is None:
        cd = Cooldown(session_id=session.id)
        db.add(cd)
    cd.rating = rating
    cd.energy = energy
    cd.bien = bien
    cd.error = error
    cd.manana = manana


def _import_months(db: Session, user: User, mes: dict[str, Any]) -> None:
    for mes_key, datos in mes.items():
        if not isinstance(datos, dict):
            continue
        goal = db.scalar(
            select(MonthGoal).where(
                MonthGoal.user_id == user.id, MonthGoal.mes == mes_key
            )
        )
        if goal is None:
            db.add(MonthGoal(user_id=user.id, mes=mes_key, datos=datos))
        else:
            goal.datos = datos


def _import_mejoras(db: Session, user: User, mejoras: list[dict[str, Any]]) -> None:
    for m in mejoras:
        if not isinstance(m, dict) or not isinstance(m.get("texto"), str):
            continue
        fecha = _parse_date(m.get("fecha")) or date.today()
        from_cooldown = bool(m.get("fromCooldown", False))
        existing = db.scalar(
            select(Mejora).where(
                Mejora.user_id == user.id,
                Mejora.texto == m["texto"],
                Mejora.fecha == fecha,
                Mejora.from_cooldown == from_cooldown,
            )
        )
        archived = bool(m.get("archived", False))
        if existing is None:
            db.add(
                Mejora(
                    user_id=user.id,
                    texto=m["texto"],
                    fecha=fecha,
                    archived=archived,
                    from_cooldown=from_cooldown,
                    source_key=None,
                )
            )
        else:
            existing.archived = archived


def _norm_dir_item(item: dict[str, Any]) -> dict[str, Any]:
    """Normaliza un item de dirección legacy (`titulo`/`porqué`/`fechaObj`) a la
    forma del esquema nuevo (`texto`/`porque`/`fecha_objetivo`/`fecha`)."""
    fobj = _parse_date(item.get("fechaObj"))
    return {
        "texto": str(item.get("titulo") or item.get("texto") or ""),
        "porque": str(item.get("porqué") or item.get("porque") or ""),
        "fecha_objetivo": fobj.isoformat() if fobj else None,
        "fecha": (_parse_date(item.get("fecha")) or date.today()).isoformat(),
    }


def _import_dirs(db: Session, user: User, dirs: dict[str, Any]) -> None:
    items = dirs.get("items")
    if isinstance(items, list):
        for orden, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            norm = _norm_dir_item(item)
            if not norm["texto"]:
                continue
            fecha_alta = date.fromisoformat(norm["fecha"])
            existing = db.scalar(
                select(DirectionItem).where(
                    DirectionItem.user_id == user.id,
                    DirectionItem.texto == norm["texto"],
                    DirectionItem.fecha == fecha_alta,
                )
            )
            fobj = (
                date.fromisoformat(norm["fecha_objetivo"])
                if norm["fecha_objetivo"]
                else None
            )
            if existing is None:
                db.add(
                    DirectionItem(
                        user_id=user.id,
                        texto=norm["texto"],
                        porque=norm["porque"],
                        fecha_objetivo=fobj,
                        fecha=fecha_alta,
                        orden=orden,
                    )
                )
            else:
                existing.porque = norm["porque"]
                existing.fecha_objetivo = fobj
                existing.orden = orden

    snapshots = dirs.get("snapshots")
    if isinstance(snapshots, list):
        for snap in snapshots:
            if not isinstance(snap, dict):
                continue
            fecha = _parse_date(snap.get("fecha"))
            if fecha is None:
                continue
            porque = str(snap.get("porqué") or snap.get("porque") or "")
            snap_items = [
                _norm_dir_item(it)
                for it in snap.get("items", [])
                if isinstance(it, dict)
            ]
            existing_snap = db.scalar(
                select(DirectionSnapshot).where(
                    DirectionSnapshot.user_id == user.id,
                    DirectionSnapshot.fecha == fecha,
                )
            )
            if existing_snap is None:
                db.add(
                    DirectionSnapshot(
                        user_id=user.id, fecha=fecha, items=snap_items, porque=porque
                    )
                )
            else:
                existing_snap.items = snap_items
                existing_snap.porque = porque


def _import_pt4(db: Session, user: User, pt4: dict[str, Any]) -> None:
    for fecha_str, vals in pt4.items():
        fecha = _parse_date(fecha_str)
        if fecha is None or not isinstance(vals, dict):
            continue
        row = db.scalar(
            select(Pt4Day).where(Pt4Day.user_id == user.id, Pt4Day.fecha == fecha)
        )
        horas = _as_float(vals.get("horas"))
        manos = _as_int(vals.get("manos")) or 0
        if row is None:
            db.add(Pt4Day(user_id=user.id, fecha=fecha, horas=horas, manos=manos))
        else:
            row.horas = horas
            row.manos = manos


def _import_estudio_horas(db: Session, user: User, estudio: dict[str, Any]) -> None:
    for fecha_str, horas in estudio.items():
        fecha = _parse_date(fecha_str)
        if fecha is None:
            continue
        row = db.scalar(
            select(EstudioHoras).where(
                EstudioHoras.user_id == user.id, EstudioHoras.fecha == fecha
            )
        )
        if row is None:
            db.add(EstudioHoras(user_id=user.id, fecha=fecha, horas=_as_float(horas)))
        else:
            row.horas = _as_float(horas)


def _import_cal(db: Session, user: User, cal: dict[str, Any]) -> None:
    for week in cal.values():
        if not isinstance(week, dict):
            continue
        for fecha_str, blocks in week.items():
            fecha = _parse_date(fecha_str)
            if fecha is None or not isinstance(blocks, list):
                continue
            for b in blocks:
                if not isinstance(b, dict) or not isinstance(b.get("texto"), str):
                    continue
                existing = db.scalar(
                    select(WeeklyBlock).where(
                        WeeklyBlock.user_id == user.id,
                        WeeklyBlock.fecha == fecha,
                        WeeklyBlock.texto == b["texto"],
                    )
                )
                done = bool(b.get("done", False))
                if existing is None:
                    db.add(
                        WeeklyBlock(
                            user_id=user.id, fecha=fecha, texto=b["texto"], done=done
                        )
                    )
                else:
                    existing.done = done


def _import_descanso(db: Session, user: User, descanso: dict[str, Any]) -> None:
    for fecha_str, val in descanso.items():
        if not val:
            continue
        fecha = _parse_date(fecha_str)
        if fecha is None:
            continue
        existing = db.scalar(
            select(RestDay).where(
                RestDay.user_id == user.id, RestDay.fecha == fecha
            )
        )
        if existing is None:
            db.add(RestDay(user_id=user.id, fecha=fecha))


def _import_frases(db: Session, user: User, frases: list[str]) -> None:
    for frase in frases:
        if not isinstance(frase, str) or not frase.strip():
            continue
        existing = db.scalar(
            select(MotivationalPhrase).where(
                MotivationalPhrase.user_id == user.id,
                MotivationalPhrase.frase == frase,
            )
        )
        if existing is None:
            db.add(MotivationalPhrase(user_id=user.id, frase=frase))


def _apply_settings(user: User, legacy: LegacyDB, dark_mode: bool) -> None:
    """Vuelca streak/last_streak, dir_porque y dark_mode a `users.settings`.

    Reasigna el dict entero para que SQLAlchemy vea el cambio en el JSONB.
    """
    settings = dict(user.settings)
    settings["streak"] = legacy.streak
    settings["last_streak"] = legacy.lastStreak
    if dark_mode:
        settings["dark_mode"] = True
    porque = (
        legacy.dirs.get("porqué") or legacy.dirs.get("porque")
        if isinstance(legacy.dirs, dict)
        else None
    )
    if isinstance(porque, str) and porque:
        settings["dir_porque"] = porque
    user.settings = settings


def _count(db: Session, user: User) -> ImportSummary:
    def n(stmt: Any) -> int:
        return db.scalar(stmt) or 0

    sess_ids = select(SessionModel.id).where(SessionModel.user_id == user.id)
    return ImportSummary(
        dias=n(
            select(func.count(func.distinct(SessionModel.fecha))).where(
                SessionModel.user_id == user.id
            )
        ),
        sessions=n(select(func.count()).select_from(SessionModel).where(
            SessionModel.user_id == user.id)),
        session_habits=n(
            select(func.count()).select_from(SessionHabit).where(
                SessionHabit.session_id.in_(sess_ids))
        ),
        cooldowns=n(
            select(func.count()).select_from(Cooldown).where(
                Cooldown.session_id.in_(sess_ids))
        ),
        months=n(select(func.count()).select_from(MonthGoal).where(
            MonthGoal.user_id == user.id)),
        mejoras=n(select(func.count()).select_from(Mejora).where(
            Mejora.user_id == user.id)),
        direction_items=n(select(func.count()).select_from(DirectionItem).where(
            DirectionItem.user_id == user.id)),
        direction_snapshots=n(select(func.count()).select_from(DirectionSnapshot).where(
            DirectionSnapshot.user_id == user.id)),
        pt4=n(select(func.count()).select_from(Pt4Day).where(
            Pt4Day.user_id == user.id)),
        estudio_horas=n(select(func.count()).select_from(EstudioHoras).where(
            EstudioHoras.user_id == user.id)),
        weekly_blocks=n(select(func.count()).select_from(WeeklyBlock).where(
            WeeklyBlock.user_id == user.id)),
        rest_days=n(select(func.count()).select_from(RestDay).where(
            RestDay.user_id == user.id)),
        frases=n(select(func.count()).select_from(MotivationalPhrase).where(
            MotivationalPhrase.user_id == user.id)),
    )


def import_legacy(db: Session, user: User, data: LegacyImportIn) -> ImportSummary:
    """Vuelca el volcado legacy al usuario autenticado y devuelve los conteos.

    No hace `commit()` — el router es quien confirma la transacción.
    """
    legacy, dark_mode = parse_import(data)
    dirs = legacy.dirs if isinstance(legacy.dirs, dict) else {}

    _import_sessions(db, user, legacy.dias)
    _import_months(db, user, legacy.mes)
    _import_mejoras(db, user, legacy.mejoras)
    _import_dirs(db, user, dirs)
    _import_pt4(db, user, legacy.pt4)
    _import_estudio_horas(db, user, legacy.estudio_horas)
    _import_cal(db, user, legacy.cal)
    _import_descanso(db, user, legacy.descanso)
    _import_frases(db, user, legacy.frases)
    _apply_settings(user, legacy, dark_mode)

    db.flush()
    return _count(db, user)
