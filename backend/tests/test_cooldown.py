from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Mejora, User

MakeUser = Callable[..., tuple[User, str]]

FECHA = "2026-07-13"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _session_id(client: TestClient, token: str) -> int:
    resp = client.get(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token))
    assert resp.status_code == 200
    return int(resp.json()[0]["id"])


def _mejoras(db: Session, user: User) -> list[Mejora]:
    return list(db.scalars(select(Mejora).where(Mejora.user_id == user.id)).all())


def test_put_cooldown_upserts_and_marks_saved(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    sid = _session_id(client, token)
    payload = {
        "rating": 7,
        "energy": 4,
        "bien": "Mantuve la calma",
        "error": "Jugué 20 min con tilt",
        "manana": "Parar a 2 buy-ins",
    }
    resp = client.put(f"/api/v1/sessions/{sid}/cooldown", json=payload, headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["rating"] == 7
    assert body["energy"] == 4
    assert body["bien"] == "Mantuve la calma"

    # La sesión queda marcada cool_saved y expone el cooldown embebido.
    reload = client.get(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token)).json()[0]
    assert reload["cool_saved"] is True
    assert reload["cooldown"]["manana"] == "Parar a 2 buy-ins"


def test_cooldown_null_before_save(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    s = client.get(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token)).json()[0]
    assert s["cool_saved"] is False
    assert s["cooldown"] is None


def test_cooldown_generates_mejora_idempotent(
    client: TestClient, make_user: MakeUser, db: Session
) -> None:
    user, token = make_user()
    sid = _session_id(client, token)

    client.put(
        f"/api/v1/sessions/{sid}/cooldown",
        json={"error": "Jugué en tilt"},
        headers=_auth(token),
    )
    mejoras = _mejoras(db, user)
    assert len(mejoras) == 1
    assert mejoras[0].texto == "Jugué en tilt"
    assert mejoras[0].from_cooldown is True
    assert mejoras[0].fecha.isoformat() == FECHA

    # Re-guardar con otro error no duplica: actualiza la misma mejora.
    client.put(
        f"/api/v1/sessions/{sid}/cooldown",
        json={"error": "Jugué en tilt otra vez"},
        headers=_auth(token),
    )
    mejoras = _mejoras(db, user)
    assert len(mejoras) == 1
    assert mejoras[0].texto == "Jugué en tilt otra vez"


def test_cooldown_empty_error_no_mejora(
    client: TestClient, make_user: MakeUser, db: Session
) -> None:
    user, token = make_user()
    sid = _session_id(client, token)
    client.put(
        f"/api/v1/sessions/{sid}/cooldown",
        json={"error": "   ", "bien": "todo bien"},
        headers=_auth(token),
    )
    assert _mejoras(db, user) == []


def test_cool_extra_via_habit_endpoints(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    sid = _session_id(client, token)
    created = client.post(
        f"/api/v1/sessions/{sid}/habits",
        json={"tipo": "cool_extra", "texto": "Paré a tiempo con tilt"},
        headers=_auth(token),
    )
    assert created.status_code == 201
    assert created.json()["tipo"] == "cool_extra"
    hid = created.json()["id"]

    # Aparece en la sesión y se puede marcar y borrar como cualquier hábito.
    reload = client.get(f"/api/v1/days/{FECHA}/sessions", headers=_auth(token)).json()[0]
    assert any(h["tipo"] == "cool_extra" for h in reload["habits"])

    toggled = client.patch(
        f"/api/v1/sessions/{sid}/habits/{hid}",
        json={"done": True},
        headers=_auth(token),
    )
    assert toggled.json()["done"] is True
    assert (
        client.delete(
            f"/api/v1/sessions/{sid}/habits/{hid}", headers=_auth(token)
        ).status_code
        == 204
    )


def test_cooldown_rating_out_of_range(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    sid = _session_id(client, token)
    assert (
        client.put(
            f"/api/v1/sessions/{sid}/cooldown",
            json={"rating": 11},
            headers=_auth(token),
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/api/v1/sessions/{sid}/cooldown",
            json={"energy": 0},
            headers=_auth(token),
        ).status_code
        == 422
    )


def test_cooldown_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    sid = _session_id(client, token_a)
    resp = client.put(
        f"/api/v1/sessions/{sid}/cooldown",
        json={"rating": 5},
        headers=_auth(token_b),
    )
    assert resp.status_code == 404
