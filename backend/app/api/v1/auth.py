import jwt
from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.core.security import (
    REFRESH_TOKEN,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.models.user import User
from app.schemas.auth import LoginIn, RefreshIn, RegisterIn, TokenOut, UserOut
from app.services.users import authenticate, create_user, get_user_by_email

router = APIRouter(prefix="/auth", tags=["auth"])


def _tokens_for(user: User) -> TokenOut:
    subject = str(user.id)
    return TokenOut(
        access_token=create_access_token(subject),
        refresh_token=create_refresh_token(subject),
    )


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, db: DbSession) -> TokenOut:
    if get_user_by_email(db, data.email) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El email ya está registrado"
        )
    user = create_user(db, email=data.email, password=data.password)
    db.commit()
    return _tokens_for(user)


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: DbSession) -> TokenOut:
    user = authenticate(db, email=data.email, password=data.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas"
        )
    return _tokens_for(user)


@router.post("/refresh", response_model=TokenOut)
def refresh(data: RefreshIn, db: DbSession) -> TokenOut:
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token inválido"
    )
    try:
        payload = decode_token(data.refresh_token)
    except jwt.PyJWTError:
        raise invalid from None
    if payload.get("type") != REFRESH_TOKEN or payload.get("sub") is None:
        raise invalid
    user = db.get(User, int(payload["sub"]))
    if user is None or not user.activo:
        raise invalid
    return _tokens_for(user)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> User:
    return user
