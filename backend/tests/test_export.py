from collections.abc import Callable

from fastapi.testclient import TestClient

from app.models import User

MakeUser = Callable[..., tuple[User, str]]

FECHA = "2026-07-13"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_export_empty_user(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.get("/api/v1/me/export", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["template"] == {"mental": [], "estudio": []}
    assert body["sessions"] == []
    assert body["months"] == []
    assert body["direction"] == {"items": [], "porque": ""}
    assert body["direction_snapshots"] == []
    assert body["mejoras"] == []
    assert body["motivational_phrases"] == []
    assert body["pt4"] == []
    assert body["estudio_horas"] == []
    assert body["settings"]["dark_mode"] is False
    assert "exported_at" in body


def test_export_includes_all_data(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    headers = _auth(token)

    # Un poco de cada recurso.
    client.get(f"/api/v1/days/{FECHA}/sessions", headers=headers)
    client.post("/api/v1/mejoras", json={"texto": "Autopilot", "fecha": FECHA}, headers=headers)
    client.post("/api/v1/motivational-phrases", json={"frase": "Un dia a la vez"}, headers=headers)
    client.put("/api/v1/months/2026-07", json={"hvol": 60, "saved": True}, headers=headers)
    client.post(
        "/api/v1/direction/items", json={"texto": "Asentarme en NL500"}, headers=headers
    )
    client.put("/api/v1/direction/save", json={"porque": "Libertad"}, headers=headers)
    client.put(
        f"/api/v1/days/{FECHA}/estudio-horas", json={"horas": 2.0}, headers=headers
    )
    client.put("/api/v1/me/settings", json={"dark_mode": True}, headers=headers)

    body = client.get("/api/v1/me/export", headers=headers).json()

    assert len(body["sessions"]) == 1
    assert len(body["mejoras"]) == 1
    assert len(body["motivational_phrases"]) == 1
    assert len(body["months"]) == 1
    assert len(body["direction"]["items"]) == 1
    assert body["direction"]["porque"] == "Libertad"
    assert len(body["direction_snapshots"]) == 1
    assert len(body["estudio_horas"]) == 1
    assert body["settings"]["dark_mode"] is True


def test_export_includes_unsaved_sessions(client: TestClient, make_user: MakeUser) -> None:
    """A diferencia de /history, el backup incluye TODO, no solo lo guardado."""
    _u, token = make_user()
    headers = _auth(token)
    client.get(f"/api/v1/days/{FECHA}/sessions", headers=headers)  # crea la sesión, sin guardar

    body = client.get("/api/v1/me/export", headers=headers).json()
    assert len(body["sessions"]) == 1
    assert body["sessions"][0]["saved"] is False

    history = client.get("/api/v1/history", headers=headers).json()
    assert history == []  # /history sí la omite


def test_export_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    client.post(
        "/api/v1/mejoras", json={"texto": "De A", "fecha": FECHA}, headers=_auth(token_a)
    )

    body_b = client.get("/api/v1/me/export", headers=_auth(token_b)).json()
    assert body_b["mejoras"] == []
