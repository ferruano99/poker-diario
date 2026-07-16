import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import DbSession, require_feature
from app.models.user import User
from app.schemas.month import MonthData, MonthOut
from app.services import month as svc

router = APIRouter(tags=["months"])

RoutineUser = Annotated[User, Depends(require_feature("rutina"))]

_MES_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _validate_mes(mes: str) -> str:
    if not _MES_RE.match(mes):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El mes debe tener formato YYYY-MM",
        )
    return mes


@router.get("/months", response_model=list[MonthOut])
def get_months(
    user: RoutineUser,
    db: DbSession,
    saved_only: Annotated[bool, Query()] = False,
) -> list[MonthOut]:
    return [
        MonthOut(mes=g.mes, datos=MonthData.model_validate(g.datos))
        for g in svc.list_months(db, user, saved_only=saved_only)
    ]


@router.get("/months/{mes}", response_model=MonthOut)
def get_month(mes: str, user: RoutineUser, db: DbSession) -> MonthOut:
    """Devuelve el mes; si no existe, uno vacío (como getMonthData del legacy).

    Así la vista Mes no distingue entre "mes nuevo" y "mes guardado vacío" —
    igual que el legacy, que crea el objeto al vuelo al navegar hasta él.
    """
    _validate_mes(mes)
    goal = svc.get_month(db, user, mes)
    datos = MonthData.model_validate(goal.datos) if goal else MonthData()
    return MonthOut(mes=mes, datos=datos)


@router.put("/months/{mes}", response_model=MonthOut)
def put_month(mes: str, datos: MonthData, user: RoutineUser, db: DbSession) -> MonthOut:
    _validate_mes(mes)
    goal = svc.put_month(db, user, mes, datos)
    db.commit()
    return MonthOut(mes=goal.mes, datos=MonthData.model_validate(goal.datos))
