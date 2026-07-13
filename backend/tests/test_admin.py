from collections.abc import Callable

from fastapi.testclient import TestClient

from app.models import Plan, Role, User

MakeUser = Callable[..., tuple[User, str]]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_list_users_forbidden_for_user(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(role=Role.user)
    resp = client.get("/api/v1/admin/users", headers=_auth(token))
    assert resp.status_code == 403


def test_list_users_as_admin(client: TestClient, make_user: MakeUser) -> None:
    # Un admin puede tener cualquier plan; aquí free a propósito.
    _admin, token = make_user(role=Role.admin, plan=Plan.free)
    make_user(role=Role.user)
    make_user(role=Role.user)

    resp = client.get("/api/v1/admin/users", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 3
    assert body["limit"] == 50
    assert body["offset"] == 0
    assert len(body["items"]) == body["total"]
    assert {"id", "email", "plan", "role", "activo"} <= body["items"][0].keys()


def test_list_users_pagination(client: TestClient, make_user: MakeUser) -> None:
    _admin, token = make_user(role=Role.admin)
    make_user(role=Role.user)
    make_user(role=Role.user)

    resp = client.get("/api/v1/admin/users?limit=2&offset=0", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["items"]) == 2
    assert body["total"] >= 3


def test_patch_forbidden_for_user(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(role=Role.user)
    target, _ = make_user(role=Role.user)
    resp = client.patch(
        f"/api/v1/admin/users/{target.id}",
        json={"plan": "full"},
        headers=_auth(token),
    )
    assert resp.status_code == 403


def test_patch_changes_plan_role_activo(
    client: TestClient, make_user: MakeUser
) -> None:
    _admin, token = make_user(role=Role.admin)
    target, _ = make_user(role=Role.user, plan=Plan.free)

    resp = client.patch(
        f"/api/v1/admin/users/{target.id}",
        json={"plan": "full", "role": "admin", "activo": False},
        headers=_auth(token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["plan"] == "full"
    assert body["role"] == "admin"
    assert body["activo"] is False


def test_patch_partial_only_touches_sent_fields(
    client: TestClient, make_user: MakeUser
) -> None:
    _admin, token = make_user(role=Role.admin)
    target, _ = make_user(role=Role.user, plan=Plan.free)

    resp = client.patch(
        f"/api/v1/admin/users/{target.id}",
        json={"plan": "basic"},
        headers=_auth(token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["plan"] == "basic"
    assert body["role"] == "user"  # sin cambios
    assert body["activo"] is True  # sin cambios


def test_patch_unknown_user_404(client: TestClient, make_user: MakeUser) -> None:
    _admin, token = make_user(role=Role.admin)
    resp = client.patch(
        "/api/v1/admin/users/999999",
        json={"plan": "full"},
        headers=_auth(token),
    )
    assert resp.status_code == 404


def test_admin_cannot_demote_self(client: TestClient, make_user: MakeUser) -> None:
    admin, token = make_user(role=Role.admin)
    resp = client.patch(
        f"/api/v1/admin/users/{admin.id}",
        json={"role": "user"},
        headers=_auth(token),
    )
    assert resp.status_code == 400


def test_admin_cannot_deactivate_self(client: TestClient, make_user: MakeUser) -> None:
    admin, token = make_user(role=Role.admin)
    resp = client.patch(
        f"/api/v1/admin/users/{admin.id}",
        json={"activo": False},
        headers=_auth(token),
    )
    assert resp.status_code == 400


def test_admin_can_change_own_plan(client: TestClient, make_user: MakeUser) -> None:
    admin, token = make_user(role=Role.admin, plan=Plan.free)
    resp = client.patch(
        f"/api/v1/admin/users/{admin.id}",
        json={"plan": "full"},
        headers=_auth(token),
    )
    assert resp.status_code == 200
    assert resp.json()["plan"] == "full"
