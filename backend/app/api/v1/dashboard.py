from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import DbSession, require_feature
from app.models.dashboard import Pt4Day
from app.models.user import User
from app.schemas.dashboard import (
    EstudioHorasIn,
    EstudioHorasOut,
    Pt4DayOut,
    Pt4ImportIn,
    Pt4ImportOut,
)
from app.services import dashboard as svc

router = APIRouter(tags=["dashboard"])

# Los datos del Dashboard forman parte de la rutina: feature "rutina".
RoutineUser = Annotated[User, Depends(require_feature("rutina"))]

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontrado")


# ── PT4 (horas/manos) ──
@router.get("/pt4", response_model=list[Pt4DayOut])
def get_pt4(
    user: RoutineUser,
    db: DbSession,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
) -> list[Pt4Day]:
    return svc.list_pt4(db, user, date_from=date_from, date_to=date_to)


@router.post("/pt4/import", response_model=Pt4ImportOut)
def import_pt4(data: Pt4ImportIn, user: RoutineUser, db: DbSession) -> Pt4ImportOut:
    imported = svc.import_pt4(db, user, data.content)
    db.commit()
    return Pt4ImportOut(imported_days=imported)


@router.delete("/days/{fecha}/pt4", status_code=status.HTTP_204_NO_CONTENT)
def delete_pt4_day(fecha: date, user: RoutineUser, db: DbSession) -> None:
    day = svc.get_pt4_day(db, user, fecha)
    if day is None:
        raise _NOT_FOUND
    svc.delete_pt4_day(db, day)
    db.commit()


# ── Horas de estudio ──
@router.get("/estudio-horas", response_model=list[EstudioHorasOut])
def list_estudio_horas(
    user: RoutineUser,
    db: DbSession,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
) -> list[EstudioHorasOut]:
    rows = svc.list_estudio_horas(db, user, date_from=date_from, date_to=date_to)
    return [EstudioHorasOut(fecha=r.fecha, horas=r.horas) for r in rows]


@router.get("/days/{fecha}/estudio-horas", response_model=EstudioHorasOut)
def get_estudio_horas(fecha: date, user: RoutineUser, db: DbSession) -> EstudioHorasOut:
    row = svc.get_estudio_horas(db, user, fecha)
    return EstudioHorasOut(fecha=fecha, horas=row.horas if row else None)


@router.put("/days/{fecha}/estudio-horas", response_model=EstudioHorasOut)
def put_estudio_horas(
    fecha: date, data: EstudioHorasIn, user: RoutineUser, db: DbSession
) -> EstudioHorasOut:
    row = svc.put_estudio_horas(db, user, fecha, data.horas)
    db.commit()
    return EstudioHorasOut(fecha=fecha, horas=row.horas if row else None)
