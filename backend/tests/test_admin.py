from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.db import get_db
from app.models import Plan, Role, User


def _client_with_admin_route(db: Session) -> TestClient:
    app = FastAPI()

    @app.get("/admin-only")
    def _route(user: Annotated[User, Depends(require_admin)]) -> dict[str, bool]:
        return {"ok": True}

    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


MakeUser = Callable[..., tuple[User, str]]


def test_normal_user_forbidden(db: Session, make_user: MakeUser) -> None:
    _user, token = make_user(role=Role.user)
    client = _client_with_admin_route(db)
    resp = client.get("/admin-only", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


def test_admin_allowed(db: Session, make_user: MakeUser) -> None:
    # Un admin puede tener cualquier plan; aquí free a propósito.
    _user, token = make_user(role=Role.admin, plan=Plan.free)
    client = _client_with_admin_route(db)
    resp = client.get("/admin-only", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
