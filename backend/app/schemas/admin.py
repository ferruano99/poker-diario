from pydantic import BaseModel

from app.models.user import Plan, Role
from app.schemas.auth import UserOut


class AdminUserUpdate(BaseModel):
    """Campos mutables desde admin. Todos opcionales: solo se aplican los enviados."""

    plan: Plan | None = None
    role: Role | None = None
    activo: bool | None = None


class PaginatedUsers(BaseModel):
    items: list[UserOut]
    total: int
    limit: int
    offset: int
