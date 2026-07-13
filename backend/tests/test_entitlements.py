from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.deps import require_feature
from app.core.db import get_db
from app.models import Plan, Role, User


def _client_with_feature_route(db: Session) -> TestClient:
    app = FastAPI()

    @app.get("/needs-import-docx")
    def _route(
        user: Annotated[User, Depends(require_feature("import_docx"))],
    ) -> dict[str, bool]:
        return {"ok": True}

    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


MakeUser = Callable[..., tuple[User, str]]


def test_free_user_forbidden_on_full_feature(db: Session, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.free)
    client = _client_with_feature_route(db)
    resp = client.get(
        "/needs-import-docx", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403


def test_changing_plan_unlocks_feature(db: Session, make_user: MakeUser) -> None:
    user, token = make_user(plan=Plan.free)
    client = _client_with_feature_route(db)
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/needs-import-docx", headers=headers).status_code == 403

    # Subir el plan a full desbloquea la feature con el mismo token.
    user.plan = Plan.full
    db.commit()
    assert client.get("/needs-import-docx", headers=headers).status_code == 200


def test_full_plan_allowed(db: Session, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.full, role=Role.user)
    client = _client_with_feature_route(db)
    resp = client.get(
        "/needs-import-docx", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
