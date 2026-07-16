from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import DbSession, require_feature
from app.models.mejora import Mejora
from app.models.user import User
from app.schemas.mejora import MejoraIn, MejoraOut, MejoraPatch
from app.services import mejora as svc

router = APIRouter(tags=["mejoras"])

# Las mejoras son parte de la rutina (nacen del cooldown): feature "rutina".
RoutineUser = Annotated[User, Depends(require_feature("rutina"))]

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontrado")


@router.get("/mejoras", response_model=list[MejoraOut])
def get_mejoras(
    user: RoutineUser,
    db: DbSession,
    archived: Annotated[bool | None, Query()] = None,
) -> list[Mejora]:
    return svc.list_mejoras(db, user, archived=archived)


@router.post("/mejoras", response_model=MejoraOut, status_code=status.HTTP_201_CREATED)
def post_mejora(data: MejoraIn, user: RoutineUser, db: DbSession) -> Mejora:
    mejora = svc.add_mejora(db, user, data.texto, data.fecha or date.today())
    db.commit()
    return mejora


@router.patch("/mejoras/{mejora_id}", response_model=MejoraOut)
def patch_mejora(
    mejora_id: int, data: MejoraPatch, user: RoutineUser, db: DbSession
) -> Mejora:
    mejora = svc.get_owned_mejora(db, user, mejora_id)
    if mejora is None:
        raise _NOT_FOUND
    svc.set_archived(db, mejora, data.archived)
    db.commit()
    return mejora


@router.delete("/mejoras/{mejora_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mejora(mejora_id: int, user: RoutineUser, db: DbSession) -> None:
    mejora = svc.get_owned_mejora(db, user, mejora_id)
    if mejora is None:
        raise _NOT_FOUND
    svc.delete_mejora(db, mejora)
    db.commit()
