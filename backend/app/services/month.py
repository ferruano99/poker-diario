from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.month import MonthGoal
from app.models.user import User
from app.schemas.month import MonthData


def get_month(db: Session, user: User, mes: str) -> MonthGoal | None:
    return db.scalar(
        select(MonthGoal).where(MonthGoal.user_id == user.id, MonthGoal.mes == mes)
    )


def put_month(db: Session, user: User, mes: str, datos: MonthData) -> MonthGoal:
    """Upsert del mes (único por user+mes): re-guardar actualiza, no duplica."""
    goal = get_month(db, user, mes)
    payload = datos.model_dump(mode="json")
    if goal is None:
        goal = MonthGoal(user_id=user.id, mes=mes, datos=payload)
        db.add(goal)
    else:
        goal.datos = payload
    db.flush()
    return goal


def list_months(db: Session, user: User, *, saved_only: bool = False) -> list[MonthGoal]:
    """Meses del usuario, más reciente primero (orden del Historial legacy).

    `saved_only` replica el filtro de renderHistMeses: en el Historial solo
    aparecen los meses que el usuario llegó a guardar.
    """
    stmt = select(MonthGoal).where(MonthGoal.user_id == user.id)
    if saved_only:
        stmt = stmt.where(MonthGoal.datos["saved"].as_boolean())
    return list(db.scalars(stmt.order_by(MonthGoal.mes.desc())).all())
