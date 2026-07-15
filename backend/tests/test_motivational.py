from collections.abc import Callable

from fastapi.testclient import TestClient

from app.models import User

MakeUser = Callable[..., tuple[User, str]]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_list_empty_initially(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.get("/api/v1/motivational-phrases", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json() == []


def test_add_and_list_phrase(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    created = client.post(
        "/api/v1/motivational-phrases",
        json={"frase": "El proceso es el resultado"},
        headers=_auth(token),
    )
    assert created.status_code == 201
    assert created.json()["frase"] == "El proceso es el resultado"

    listed = client.get("/api/v1/motivational-phrases", headers=_auth(token)).json()
    assert len(listed) == 1
    assert listed[0]["frase"] == "El proceso es el resultado"


def test_add_multiple_preserves_order(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    for texto in ["Primera", "Segunda", "Tercera"]:
        client.post(
            "/api/v1/motivational-phrases", json={"frase": texto}, headers=_auth(token)
        )
    listed = client.get("/api/v1/motivational-phrases", headers=_auth(token)).json()
    assert [p["frase"] for p in listed] == ["Primera", "Segunda", "Tercera"]


def test_add_rejects_empty_text(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.post(
        "/api/v1/motivational-phrases", json={"frase": ""}, headers=_auth(token)
    )
    assert resp.status_code == 422


def test_delete_phrase(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    created = client.post(
        "/api/v1/motivational-phrases", json={"frase": "Borrar esta"}, headers=_auth(token)
    ).json()
    resp = client.delete(
        f"/api/v1/motivational-phrases/{created['id']}", headers=_auth(token)
    )
    assert resp.status_code == 204
    assert client.get("/api/v1/motivational-phrases", headers=_auth(token)).json() == []


def test_isolation_list_and_delete(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    created = client.post(
        "/api/v1/motivational-phrases", json={"frase": "De A"}, headers=_auth(token_a)
    ).json()

    # B no ve las frases de A.
    assert client.get("/api/v1/motivational-phrases", headers=_auth(token_b)).json() == []
    # B no puede borrar una frase de A.
    assert (
        client.delete(
            f"/api/v1/motivational-phrases/{created['id']}", headers=_auth(token_b)
        ).status_code
        == 404
    )
