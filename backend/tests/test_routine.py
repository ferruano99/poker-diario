from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from app.models import Plan, User

MakeUser = Callable[..., tuple[User, str]]

FECHA = "2026-07-13"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _first_session(client: TestClient, token: str) -> dict[str, Any]:
    resp = client.get(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token))
    assert resp.status_code == 200
    sessions: list[dict[str, Any]] = resp.json()
    return sessions[0]


def test_get_day_autocreates_session(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.get(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    s = body[0]
    assert s["fecha"] == FECHA
    assert s["indice"] == 0
    assert s["saved"] is False
    assert s["cool_saved"] is False
    assert s["habits"] == []


def test_template_put_get_roundtrip(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    payload = {
        "mental": [{"texto": "Meditar 10 min"}],
        "estudio": [{"texto": "1 mano con solver"}, {"texto": "Leer teoría"}],
    }
    resp = client.put("/api/v1/templates", json=payload, headers=_auth(token))
    assert resp.status_code == 200

    body = client.get("/api/v1/templates", headers=_auth(token)).json()
    assert [h["texto"] for h in body["mental"]] == ["Meditar 10 min"]
    assert [h["texto"] for h in body["estudio"]] == ["1 mano con solver", "Leer teoría"]


def test_template_put_replaces(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    client.put(
        "/api/v1/templates",
        json={"mental": [{"texto": "vieja"}], "estudio": []},
        headers=_auth(token),
    )
    client.put(
        "/api/v1/templates",
        json={"mental": [{"texto": "nueva"}], "estudio": []},
        headers=_auth(token),
    )
    body = client.get("/api/v1/templates", headers=_auth(token)).json()
    assert [h["texto"] for h in body["mental"]] == ["nueva"]


def test_new_session_copies_template(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    client.put(
        "/api/v1/templates",
        json={"mental": [{"texto": "A"}], "estudio": [{"texto": "B"}]},
        headers=_auth(token),
    )
    habits = _first_session(client, token)["habits"]
    assert {(h["tipo"], h["texto"]) for h in habits} == {
        ("mental", "A"),
        ("estudio", "B"),
    }
    # Una sesión adicional también se siembra desde la plantilla.
    extra = client.post(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token)).json()
    assert {(h["tipo"], h["texto"]) for h in extra["habits"]} == {
        ("mental", "A"),
        ("estudio", "B"),
    }


def test_add_toggle_delete_habit_persists(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    sid = _first_session(client, token)["id"]

    created = client.post(
        f"/api/v1/sessions/{sid}/habits",
        json={"tipo": "mental", "texto": "Meditar"},
        headers=_auth(token),
    )
    assert created.status_code == 201
    hid = created.json()["id"]
    assert created.json()["done"] is False

    toggled = client.patch(
        f"/api/v1/sessions/{sid}/habits/{hid}",
        json={"done": True},
        headers=_auth(token),
    )
    assert toggled.status_code == 200
    assert toggled.json()["done"] is True

    # Persiste al recargar.
    assert _first_session(client, token)["habits"][0]["done"] is True

    deleted = client.delete(
        f"/api/v1/sessions/{sid}/habits/{hid}", headers=_auth(token)
    )
    assert deleted.status_code == 204
    assert _first_session(client, token)["habits"] == []


def test_add_habit_rejects_empty_text(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    sid = _first_session(client, token)["id"]
    resp = client.post(
        f"/api/v1/sessions/{sid}/habits",
        json={"tipo": "mental", "texto": ""},
        headers=_auth(token),
    )
    assert resp.status_code == 422


def test_post_session_increments_indice(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    _first_session(client, token)  # crea índice 0
    created = client.post(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token))
    assert created.status_code == 201
    assert created.json()["indice"] == 1

    listing = client.get(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token)).json()
    assert [s["indice"] for s in listing] == [0, 1]


def test_save_session_persists(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    sid = _first_session(client, token)["id"]
    resp = client.patch(
        f"/api/v1/sessions/{sid}", json={"saved": True}, headers=_auth(token)
    )
    assert resp.status_code == 200
    assert resp.json()["saved"] is True
    assert _first_session(client, token)["saved"] is True


def test_delete_only_session_forbidden(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    sid = _first_session(client, token)["id"]
    resp = client.delete(f"/api/v1/sessions/{sid}", headers=_auth(token))
    assert resp.status_code == 400


def test_delete_session_when_multiple(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    _first_session(client, token)
    extra_id = client.post(
        f"/api/v1/days/{FECHA}/sessions", headers=_auth(token)
    ).json()["id"]
    resp = client.delete(f"/api/v1/sessions/{extra_id}", headers=_auth(token))
    assert resp.status_code == 204
    listing = client.get(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token)).json()
    assert len(listing) == 1


def test_isolation_user_b_cannot_touch_a(
    client: TestClient, make_user: MakeUser
) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    sid = _first_session(client, token_a)["id"]
    hid = client.post(
        f"/api/v1/sessions/{sid}/habits",
        json={"tipo": "mental", "texto": "x"},
        headers=_auth(token_a),
    ).json()["id"]

    assert (
        client.patch(
            f"/api/v1/sessions/{sid}", json={"saved": True}, headers=_auth(token_b)
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/sessions/{sid}", headers=_auth(token_b)).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/sessions/{sid}/habits",
            json={"tipo": "mental", "texto": "y"},
            headers=_auth(token_b),
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/v1/sessions/{sid}/habits/{hid}",
            json={"done": True},
            headers=_auth(token_b),
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/sessions/{sid}/habits/{hid}", headers=_auth(token_b)
        ).status_code
        == 404
    )


def test_free_plan_can_access_rutina(
    client: TestClient, make_user: MakeUser
) -> None:
    # "rutina" está en todos los planes; free debe poder usar el warmup.
    _u, token = make_user(plan=Plan.free)
    resp = client.get(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token))
    assert resp.status_code == 200


def test_requires_auth(client: TestClient) -> None:
    # Sin cabecera Authorization, HTTPBearer rechaza con 401.
    assert client.get(f"/api/v1/days/{FECHA}/sessions").status_code == 401
