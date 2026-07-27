from collections.abc import Callable
from datetime import date
from typing import Any

from fastapi.testclient import TestClient

from app.models import User

MakeUser = Callable[..., tuple[User, str]]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _add(client: TestClient, token: str, **kwargs: Any) -> dict[str, Any]:
    body = {"texto": "Asentarme en NL500", **kwargs}
    resp = client.post("/api/v1/direction/items", json=body, headers=_auth(token))
    assert resp.status_code == 201, resp.text
    return dict(resp.json())


def test_get_empty_initially(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.get("/api/v1/direction", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json() == {"items": [], "porque": ""}


def test_add_item_persists_immediately(client: TestClient, make_user: MakeUser) -> None:
    """Como addDir() del legacy: no hace falta un "guardar" para la lista."""
    _u, token = make_user()
    created = _add(
        client, token, porque="Libertad financiera", fecha_objetivo="2027-01-01"
    )
    assert created["texto"] == "Asentarme en NL500"
    assert created["porque"] == "Libertad financiera"
    assert created["fecha_objetivo"] == "2027-01-01"
    assert created["fecha"] == date.today().isoformat()

    listed = client.get("/api/v1/direction", headers=_auth(token)).json()
    assert len(listed["items"]) == 1


def test_add_rejects_empty_text(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.post(
        "/api/v1/direction/items", json={"texto": ""}, headers=_auth(token)
    )
    assert resp.status_code == 422


def test_item_has_no_done_field(client: TestClient, make_user: MakeUser) -> None:
    """La dirección no se completa con un tick (decisión deliberada, spec §4)."""
    _u, token = make_user()
    created = _add(client, token)
    assert "done" not in created


def test_delete_item(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    created = _add(client, token)
    resp = client.delete(f"/api/v1/direction/items/{created['id']}", headers=_auth(token))
    assert resp.status_code == 204
    assert client.get("/api/v1/direction", headers=_auth(token)).json()["items"] == []


def test_items_preserve_add_order(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _add(client, token, texto="Primera")
    _add(client, token, texto="Segunda")
    _add(client, token, texto="Tercera")
    listed = client.get("/api/v1/direction", headers=_auth(token)).json()
    assert [i["texto"] for i in listed["items"]] == ["Primera", "Segunda", "Tercera"]


def test_save_updates_porque_without_touching_items(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    _add(client, token)
    resp = client.put(
        "/api/v1/direction/save",
        json={"porque": "El reto intelectual"},
        headers=_auth(token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["porque"] == "El reto intelectual"
    assert len(body["items"]) == 1

    reget = client.get("/api/v1/direction", headers=_auth(token)).json()
    assert reget["porque"] == "El reto intelectual"


def test_save_creates_snapshot(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _add(client, token, texto="Direccion A", porque="Motivo A")
    client.put(
        "/api/v1/direction/save", json={"porque": "Global"}, headers=_auth(token)
    )

    snaps = client.get("/api/v1/direction/snapshots", headers=_auth(token)).json()
    assert len(snaps) == 1
    assert snaps[0]["porque"] == "Global"
    assert snaps[0]["items"] == [
        {
            "texto": "Direccion A",
            "porque": "Motivo A",
            "fecha_objetivo": None,
            "fecha": date.today().isoformat(),
        }
    ]


def test_multiple_saves_accumulate_snapshots(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    _add(client, token)
    client.put("/api/v1/direction/save", json={"porque": "v1"}, headers=_auth(token))
    client.put("/api/v1/direction/save", json={"porque": "v2"}, headers=_auth(token))

    snaps = client.get("/api/v1/direction/snapshots", headers=_auth(token)).json()
    # Más reciente primero.
    assert [s["porque"] for s in snaps] == ["v2", "v1"]


def test_snapshot_survives_item_deletion(client: TestClient, make_user: MakeUser) -> None:
    """items del snapshot es una copia congelada, no una FK."""
    _u, token = make_user()
    item = _add(client, token, texto="Se borra despues")
    client.put("/api/v1/direction/save", json={"porque": "x"}, headers=_auth(token))
    client.delete(f"/api/v1/direction/items/{item['id']}", headers=_auth(token))

    snaps = client.get("/api/v1/direction/snapshots", headers=_auth(token)).json()
    assert len(snaps) == 1
    assert snaps[0]["items"][0]["texto"] == "Se borra despues"


def test_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    item = _add(client, token_a, texto="De A")
    client.put("/api/v1/direction/save", json={"porque": "de A"}, headers=_auth(token_a))

    b_view = client.get("/api/v1/direction", headers=_auth(token_b)).json()
    assert b_view == {"items": [], "porque": ""}
    assert client.get("/api/v1/direction/snapshots", headers=_auth(token_b)).json() == []
    assert (
        client.delete(
            f"/api/v1/direction/items/{item['id']}", headers=_auth(token_b)
        ).status_code
        == 404
    )
