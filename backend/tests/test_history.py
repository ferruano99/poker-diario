from collections.abc import Callable

from fastapi.testclient import TestClient

from app.models import User

MakeUser = Callable[..., tuple[User, str]]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _session_id(client: TestClient, token: str, fecha: str) -> int:
    resp = client.get(f"/api/v1/days/{fecha}/sessions", headers=_auth(token))
    assert resp.status_code == 200
    return int(resp.json()[0]["id"])


def _save(client: TestClient, token: str, fecha: str) -> None:
    sid = _session_id(client, token, fecha)
    resp = client.patch(
        f"/api/v1/sessions/{sid}", json={"saved": True}, headers=_auth(token)
    )
    assert resp.status_code == 200


def _streak(client: TestClient, token: str) -> int:
    resp = client.get("/api/v1/auth/me", headers=_auth(token))
    assert resp.status_code == 200
    return int(resp.json()["streak"])


# ── Streak ──
def test_streak_starts_at_zero(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    assert _streak(client, token) == 0


def test_streak_increments_on_consecutive_days(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    _save(client, token, "2026-07-10")
    assert _streak(client, token) == 1
    _save(client, token, "2026-07-11")
    assert _streak(client, token) == 2
    _save(client, token, "2026-07-12")
    assert _streak(client, token) == 3


def test_streak_resets_after_a_gap(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _save(client, token, "2026-07-10")
    _save(client, token, "2026-07-11")
    assert _streak(client, token) == 2
    _save(client, token, "2026-07-13")  # se salta el 12
    assert _streak(client, token) == 1


def test_streak_idempotent_same_day(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _save(client, token, "2026-07-10")
    _save(client, token, "2026-07-11")
    assert _streak(client, token) == 2
    # Guardar otra sesión del mismo día (o re-guardar la misma) no incrementa de más.
    extra = client.post(
        "/api/v1/days/2026-07-11/sessions", headers=_auth(token)
    ).json()
    client.patch(
        f"/api/v1/sessions/{extra['id']}", json={"saved": True}, headers=_auth(token)
    )
    assert _streak(client, token) == 2


# ── Historial ──
def test_history_includes_only_saved_or_cool_saved_days(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    _save(client, token, "2026-07-10")
    # Día sin guardar: se crea al pedir sesiones del día pero no debe aparecer.
    client.get("/api/v1/days/2026-07-11/sessions", headers=_auth(token))
    sid = _session_id(client, token, "2026-07-12")
    client.put(
        f"/api/v1/sessions/{sid}/cooldown", json={"rating": 8}, headers=_auth(token)
    )

    resp = client.get("/api/v1/history", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert [d["fecha"] for d in body] == ["2026-07-12", "2026-07-10"]  # desc


def test_history_date_range_filters(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _save(client, token, "2026-07-10")
    _save(client, token, "2026-07-12")
    _save(client, token, "2026-07-14")

    resp = client.get(
        "/api/v1/history",
        params={"from": "2026-07-11", "to": "2026-07-13"},
        headers=_auth(token),
    )
    assert [d["fecha"] for d in resp.json()] == ["2026-07-12"]


def test_history_day_embeds_full_sessions(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    sid = _session_id(client, token, "2026-07-10")
    client.post(
        f"/api/v1/sessions/{sid}/habits",
        json={"tipo": "mental", "texto": "Meditar"},
        headers=_auth(token),
    )
    client.put(
        f"/api/v1/sessions/{sid}/cooldown",
        json={"rating": 9, "bien": "Buena sesión"},
        headers=_auth(token),
    )

    body = client.get("/api/v1/history", headers=_auth(token)).json()
    assert len(body) == 1
    day_sessions = body[0]["sessions"]
    assert len(day_sessions) == 1
    assert day_sessions[0]["habits"][0]["texto"] == "Meditar"
    assert day_sessions[0]["cooldown"]["bien"] == "Buena sesión"


def test_history_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    _save(client, token_a, "2026-07-10")

    body_b = client.get("/api/v1/history", headers=_auth(token_b)).json()
    assert body_b == []
