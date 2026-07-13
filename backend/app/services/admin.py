from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import Plan, Role, User


def list_users(db: Session, *, limit: int, offset: int) -> tuple[list[User], int]:
    """Devuelve una página de usuarios (ordenados por id) y el total."""
    total = db.scalar(select(func.count()).select_from(User)) or 0
    items = list(
        db.scalars(select(User).order_by(User.id).limit(limit).offset(offset)).all()
    )
    return items, total


def update_user(
    db: Session,
    user: User,
    *,
    plan: Plan | None = None,
    role: Role | None = None,
    activo: bool | None = None,
) -> User:
    """Aplica solo los campos provistos. No hace commit."""
    if plan is not None:
        user.plan = plan
    if role is not None:
        user.role = role
    if activo is not None:
        user.activo = activo
    db.flush()
    return user
