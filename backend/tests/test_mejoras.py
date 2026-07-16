from collections.abc import Callable
from datetime import date

from fastapi.testclient import TestClient

from app.models import User

MakeUser = Callable[..., tuple[User, str]]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _add(client: TestClient, token: str, texto: str, fecha: str | None = None) -> dict:  # type: ignore[type-arg]
    body: dict[str, str] = {"texto": texto}
    if fecha is not None:
        body["fecha"] = fecha
    resp = client.post("/api/v1/mejoras", json=body, headers=_auth(token))
    assert resp.status_code == 201
    return dict(resp.json())


def test_list_empty_initially(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.get("/api/v1/mejoras", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json() == []


def test_add_manual_mejora(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    created = _add(client, token, "Juego en autopilot", "2026-07-09")
    assert created["texto"] == "Juego en autopilot"
    assert created["fecha"] == "2026-07-09"
    assert created["archived"] is False
    assert created["from_cooldown"] is False


def test_add_defaults_fecha_to_today(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    created = _add(client, token, "Sin fecha explicita")
    assert created["fecha"] == date.today().isoformat()


def test_add_rejects_empty_text(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.post("/api/v1/mejoras", json={"texto": ""}, headers=_auth(token))
    assert resp.status_code == 422


def test_list_orders_by_fecha_desc(client: TestClient, make_user: MakeUser) -> None:
    """Como el sort del legacy: lo más reciente arriba."""
    _u, token = make_user()
    _add(client, token, "Antigua", "2026-07-01")
    _add(client, token, "Reciente", "2026-07-14")
    _add(client, token, "Media", "2026-07-08")

    listed = client.get("/api/v1/mejoras", headers=_auth(token)).json()
    assert [m["texto"] for m in listed] == ["Reciente", "Media", "Antigua"]


def test_archive_and_filter(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    activa = _add(client, token, "Sigue pendiente", "2026-07-10")
    archivada = _add(client, token, "Ya trabajada", "2026-07-11")

    resp = client.patch(
        f"/api/v1/mejoras/{archivada['id']}", json={"archived": True}, headers=_auth(token)
    )
    assert resp.status_code == 200
    assert resp.json()["archived"] is True

    # El Dashboard pide solo las activas.
    activas = client.get("/api/v1/mejoras?archived=false", headers=_auth(token)).json()
    assert [m["id"] for m in activas] == [activa["id"]]

    archivadas = client.get("/api/v1/mejoras?archived=true", headers=_auth(token)).json()
    assert [m["id"] for m in archivadas] == [archivada["id"]]

    # Sin filtro salen las dos.
    todas = client.get("/api/v1/mejoras", headers=_auth(token)).json()
    assert len(todas) == 2


def test_unarchive(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    mejora = _add(client, token, "Vuelve a pendientes", "2026-07-10")
    client.patch(
        f"/api/v1/mejoras/{mejora['id']}", json={"archived": True}, headers=_auth(token)
    )
    resp = client.patch(
        f"/api/v1/mejoras/{mejora['id']}", json={"archived": False}, headers=_auth(token)
    )
    assert resp.status_code == 200
    assert resp.json()["archived"] is False


def test_delete_mejora(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    mejora = _add(client, token, "Borrar esta", "2026-07-10")
    resp = client.delete(f"/api/v1/mejoras/{mejora['id']}", headers=_auth(token))
    assert resp.status_code == 204
    assert client.get("/api/v1/mejoras", headers=_auth(token)).json() == []


def test_cooldown_mejora_visible_and_flagged(
    client: TestClient, make_user: MakeUser
) -> None:
    """La mejora que nace del cooldown se lista con from_cooldown=True.

    El Dashboard usa ese flag para el badge (📋 fecha vs ✍️ Manual).
    """
    _u, token = make_user()
    session_id = client.get("/api/v1/days/2026-07-13/sessions", headers=_auth(token)).json()[
        0
    ]["id"]
    client.put(
        f"/api/v1/sessions/{session_id}/cooldown",
        json={
            "rating": 7,
            "energy": 6,
            "bien": "Buen foco",
            "error": "Pague demasiado en river",
            "manana": "Revisar river calls",
        },
        headers=_auth(token),
    )

    listed = client.get("/api/v1/mejoras", headers=_auth(token)).json()
    assert len(listed) == 1
    assert listed[0]["texto"] == "Pague demasiado en river"
    assert listed[0]["from_cooldown"] is True
    assert listed[0]["fecha"] == "2026-07-13"


def test_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    mejora = _add(client, token_a, "De A", "2026-07-10")

    assert client.get("/api/v1/mejoras", headers=_auth(token_b)).json() == []
    assert (
        client.patch(
            f"/api/v1/mejoras/{mejora['id']}", json={"archived": True}, headers=_auth(token_b)
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/mejoras/{mejora['id']}", headers=_auth(token_b)).status_code
        == 404
    )
