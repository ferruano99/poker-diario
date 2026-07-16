from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import DbSession, require_feature
from app.models.direction import DirectionItem, DirectionSnapshot
from app.models.user import User
from app.schemas.direction import (
    DirectionItemIn,
    DirectionItemOut,
    DirectionOut,
    DirectionSaveIn,
    DirectionSnapshotOut,
)
from app.services import direction as svc

router = APIRouter(prefix="/direction", tags=["direction"])

RoutineUser = Annotated[User, Depends(require_feature("rutina"))]

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontrado")


@router.get("", response_model=DirectionOut)
def get_direction(user: RoutineUser, db: DbSession) -> DirectionOut:
    items = svc.list_items(db, user)
    return DirectionOut(
        items=[DirectionItemOut.model_validate(i) for i in items],
        porque=svc.get_dir_porque(user),
    )


@router.post("/items", response_model=DirectionItemOut, status_code=status.HTTP_201_CREATED)
def post_item(data: DirectionItemIn, user: RoutineUser, db: DbSession) -> DirectionItem:
    item = svc.add_item(
        db,
        user,
        texto=data.texto,
        porque=data.porque,
        fecha_objetivo=data.fecha_objetivo,
    )
    db.commit()
    return item


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, user: RoutineUser, db: DbSession) -> None:
    item = svc.get_owned_item(db, user, item_id)
    if item is None:
        raise _NOT_FOUND
    svc.delete_item(db, item)
    db.commit()


@router.put("/save", response_model=DirectionOut)
def save_direction(data: DirectionSaveIn, user: RoutineUser, db: DbSession) -> DirectionOut:
    """Guarda el porqué global y registra un snapshot (saveDirs del legacy)."""
    svc.save_porque_and_snapshot(db, user, data.porque)
    db.commit()
    items = svc.list_items(db, user)
    return DirectionOut(
        items=[DirectionItemOut.model_validate(i) for i in items], porque=data.porque
    )


@router.get("/snapshots", response_model=list[DirectionSnapshotOut])
def get_snapshots(user: RoutineUser, db: DbSession) -> list[DirectionSnapshot]:
    return svc.list_snapshots(db, user)
