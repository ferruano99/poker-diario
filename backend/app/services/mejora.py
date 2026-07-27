from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mejora import Mejora
from app.models.user import User


def list_mejoras(db: Session, user: User, *, archived: bool | None = None) -> list[Mejora]:
    """Mejoras del usuario, más recientes primero (como el sort del legacy).

    `archived=None` devuelve todas; el Dashboard pide solo las activas.
    """
    stmt = select(Mejora).where(Mejora.user_id == user.id)
    if archived is not None:
        stmt = stmt.where(Mejora.archived == archived)
    stmt = stmt.order_by(Mejora.fecha.desc(), Mejora.id.desc())
    return list(db.scalars(stmt).all())


def add_mejora(db: Session, user: User, texto: str, fecha: date) -> Mejora:
    """Mejora manual: from_cooldown=False y sin source_key (no la dedupe nadie)."""
    mejora = Mejora(
        user_id=user.id,
        texto=texto,
        fecha=fecha,
        archived=False,
        from_cooldown=False,
    )
    db.add(mejora)
    db.flush()
    return mejora


def get_owned_mejora(db: Session, user: User, mejora_id: int) -> Mejora | None:
    mejora = db.get(Mejora, mejora_id)
    if mejora is None or mejora.user_id != user.id:
        return None
    return mejora


def set_archived(db: Session, mejora: Mejora, archived: bool) -> Mejora:
    mejora.archived = archived
    db.flush()
    return mejora


def delete_mejora(db: Session, mejora: Mejora) -> None:
    db.delete(mejora)
    db.flush()
