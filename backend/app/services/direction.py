from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.direction import DirectionItem, DirectionSnapshot
from app.models.user import User


def list_items(db: Session, user: User) -> list[DirectionItem]:
    """Direcciones del usuario en orden de creación (como el array del legacy)."""
    return list(
        db.scalars(
            select(DirectionItem)
            .where(DirectionItem.user_id == user.id)
            .order_by(DirectionItem.orden, DirectionItem.id)
        ).all()
    )


def add_item(
    db: Session,
    user: User,
    *,
    texto: str,
    porque: str,
    fecha_objetivo: date | None,
) -> DirectionItem:
    max_orden = db.scalar(
        select(DirectionItem.orden)
        .where(DirectionItem.user_id == user.id)
        .order_by(DirectionItem.orden.desc())
    )
    item = DirectionItem(
        user_id=user.id,
        texto=texto,
        porque=porque,
        fecha_objetivo=fecha_objetivo,
        fecha=date.today(),
        orden=(max_orden or 0) + 1,
    )
    db.add(item)
    db.flush()
    return item


def get_owned_item(db: Session, user: User, item_id: int) -> DirectionItem | None:
    item = db.get(DirectionItem, item_id)
    if item is None or item.user_id != user.id:
        return None
    return item


def delete_item(db: Session, item: DirectionItem) -> None:
    db.delete(item)
    db.flush()


def get_dir_porque(user: User) -> str:
    return str(user.settings.get("dir_porque", ""))


def save_porque_and_snapshot(db: Session, user: User, porque: str) -> None:
    """Guarda el porqué global y toma un snapshot — como saveDirs() del legacy.

    Reasigna `user.settings` entero (no mutar in-place) para que SQLAlchemy
    detecte el cambio en la columna JSONB, igual que el streak.
    """
    settings = dict(user.settings)
    settings["dir_porque"] = porque
    user.settings = settings

    items = list_items(db, user)
    snapshot = DirectionSnapshot(
        user_id=user.id,
        fecha=date.today(),
        items=[
            {
                "texto": item.texto,
                "porque": item.porque,
                "fecha_objetivo": item.fecha_objetivo.isoformat()
                if item.fecha_objetivo
                else None,
                "fecha": item.fecha.isoformat(),
            }
            for item in items
        ],
        porque=porque,
    )
    db.add(snapshot)
    db.flush()


def list_snapshots(db: Session, user: User) -> list[DirectionSnapshot]:
    """Snapshots más recientes primero (como el `.reverse()` del legacy)."""
    return list(
        db.scalars(
            select(DirectionSnapshot)
            .where(DirectionSnapshot.user_id == user.id)
            .order_by(DirectionSnapshot.fecha.desc(), DirectionSnapshot.id.desc())
        ).all()
    )
