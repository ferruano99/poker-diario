from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import DbSession, require_admin
from app.models.user import Role, User
from app.schemas.admin import AdminUserUpdate, PaginatedUsers
from app.schemas.auth import UserOut
from app.services.admin import list_users, update_user

router = APIRouter(prefix="/admin", tags=["admin"])

AdminUser = Annotated[User, Depends(require_admin)]


@router.get("/users", response_model=PaginatedUsers)
def get_users(
    admin: AdminUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PaginatedUsers:
    items, total = list_users(db, limit=limit, offset=offset)
    return PaginatedUsers(
        items=[UserOut.model_validate(u) for u in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/users/{user_id}", response_model=UserOut)
def patch_user(
    user_id: int,
    data: AdminUserUpdate,
    admin: AdminUser,
    db: DbSession,
) -> User:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )
    # Salvaguarda anti-bloqueo: un admin no puede quitarse su propio rol ni
    # desactivar su propia cuenta (evita quedarse sin acceso de administración).
    if target.id == admin.id:
        if data.role is not None and data.role is not Role.admin:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes cambiar tu propio rol de administrador",
            )
        if data.activo is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes desactivar tu propia cuenta",
            )
    user = update_user(
        db, target, plan=data.plan, role=data.role, activo=data.activo
    )
    db.commit()
    return user
