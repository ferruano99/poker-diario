from collections.abc import Callable
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.entitlements import has_feature
from app.core.security import ACCESS_TOKEN, decode_token
from app.models.user import Role, User

_bearer = HTTPBearer(auto_error=True)

DbSession = Annotated[Session, Depends(get_db)]

_credentials_error = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Credenciales inválidas",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)],
    db: DbSession,
) -> User:
    try:
        payload = decode_token(credentials.credentials)
    except jwt.PyJWTError:
        raise _credentials_error from None
    if payload.get("type") != ACCESS_TOKEN:
        raise _credentials_error
    subject = payload.get("sub")
    if subject is None:
        raise _credentials_error
    user = db.get(User, int(subject))
    if user is None or not user.activo:
        raise _credentials_error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_feature(feature: str) -> Callable[[User], User]:
    """Dependency factory: 403 si el plan del usuario no incluye `feature`."""

    def dependency(user: CurrentUser) -> User:
        if not has_feature(user.plan, feature):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Tu plan no incluye la funcionalidad '{feature}'",
            )
        return user

    return dependency


def require_any_feature(*features: str) -> Callable[[User], User]:
    """Dependency factory: 403 salvo que el plan incluya ALGUNA de `features`.

    Necesario cuando una capacidad la reparten features disjuntas entre planes
    (p. ej. apuntes: `apuntes_basico` en free y `apuntes` en basic/full).
    """

    def dependency(user: CurrentUser) -> User:
        if not any(has_feature(user.plan, f) for f in features):
            joined = "', '".join(features)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Tu plan no incluye ninguna de las funcionalidades '{joined}'",
            )
        return user

    return dependency


def require_admin(user: CurrentUser) -> User:
    if user.role is not Role.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol de administrador",
        )
    return user
