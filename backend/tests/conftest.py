from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.main import app as fastapi_app
from app.models import Base, Plan, Role, User
from app.services.users import create_user


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    eng = create_engine(get_settings().database_url, pool_pre_ping=True)
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """Sesión aislada por test: todo se revierte al terminar.

    `join_transaction_mode="create_savepoint"` hace que los commit() del código
    de la app ocurran dentro de un savepoint, sin tocar la transacción externa.
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def app(db: Session) -> Iterator[FastAPI]:
    def override_get_db() -> Iterator[Session]:
        yield db

    fastapi_app.dependency_overrides[get_db] = override_get_db
    yield fastapi_app
    fastapi_app.dependency_overrides.clear()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def make_user(db: Session):  # type: ignore[no-untyped-def]
    """Crea un usuario directamente en BD con plan/role dados y devuelve (user, token)."""
    from app.core.security import create_access_token

    counter = {"n": 0}

    def _make(
        *, plan: Plan = Plan.free, role: Role = Role.user, password: str = "password123"
    ) -> tuple[User, str]:
        counter["n"] += 1
        email = f"user{counter['n']}@example.com"
        user = create_user(db, email=email, password=password, plan=plan, role=role)
        db.commit()
        return user, create_access_token(str(user.id))

    return _make
