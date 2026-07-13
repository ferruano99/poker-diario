from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import AuthIdentity, AuthProvider, Plan, Role, User


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def create_user(
    db: Session,
    *,
    email: str,
    password: str,
    plan: Plan = Plan.free,
    role: Role = Role.user,
) -> User:
    """Crea un usuario con su identidad de tipo password. No hace commit."""
    user = User(
        email=email,
        password_hash=hash_password(password),
        plan=plan,
        role=role,
    )
    user.identities.append(
        AuthIdentity(provider=AuthProvider.password, provider_user_id=email)
    )
    db.add(user)
    db.flush()
    return user


def authenticate(db: Session, *, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if user is None or not user.activo or user.password_hash is None:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
