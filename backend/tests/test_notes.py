from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from app.core.entitlements import FREE_NOTES_CAP
from app.models import Plan, User

MakeUser = Callable[..., tuple[User, str]]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create(client: TestClient, token: str, **body: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {"titulo": "T", "contenido_md": "", "tags": []}
    payload.update(body)
    resp = client.post("/api/v1/notes", json=payload, headers=_auth(token))
    assert resp.status_code == 201, resp.text
    data: dict[str, Any] = resp.json()
    return data


def test_crud_apunte(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.free)
    note = _create(
        client, token, titulo="Rangos", contenido_md="# hola", tags=["Preflop", "  BTN "]
    )
    assert note["titulo"] == "Rangos"
    assert note["tags"] == ["btn", "preflop"]  # normalizados y ordenados
    assert note["source"] == "manual"

    # get
    got = client.get(f"/api/v1/notes/{note['id']}", headers=_auth(token))
    assert got.status_code == 200

    # patch reemplaza tags
    patched = client.patch(
        f"/api/v1/notes/{note['id']}",
        json={"titulo": "Rangos v2", "tags": ["postflop"]},
        headers=_auth(token),
    )
    assert patched.status_code == 200
    assert patched.json()["titulo"] == "Rangos v2"
    assert patched.json()["tags"] == ["postflop"]

    # delete
    assert client.delete(f"/api/v1/notes/{note['id']}", headers=_auth(token)).status_code == 204
    assert client.get(f"/api/v1/notes/{note['id']}", headers=_auth(token)).status_code == 404


def test_busqueda_y_filtro_tag(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.basic)
    _create(client, token, titulo="Preflop ranges", contenido_md="abrir 2.5bb", tags=["pre"])
    _create(client, token, titulo="Postflop", contenido_md="cbet en flops secos", tags=["post"])

    by_tag = client.get("/api/v1/notes?tag=pre", headers=_auth(token)).json()
    assert [n["titulo"] for n in by_tag] == ["Preflop ranges"]

    by_q_title = client.get("/api/v1/notes?q=postflop", headers=_auth(token)).json()
    assert [n["titulo"] for n in by_q_title] == ["Postflop"]

    by_q_body = client.get("/api/v1/notes?q=cbet", headers=_auth(token)).json()
    assert [n["titulo"] for n in by_q_body] == ["Postflop"]


def test_aislamiento_entre_usuarios(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user(plan=Plan.basic)
    _b, token_b = make_user(plan=Plan.basic)
    note_a = _create(client, token_a, titulo="Solo de A")

    assert client.get("/api/v1/notes", headers=_auth(token_b)).json() == []
    assert client.get(f"/api/v1/notes/{note_a['id']}", headers=_auth(token_b)).status_code == 404
    assert (
        client.delete(f"/api/v1/notes/{note_a['id']}", headers=_auth(token_b)).status_code == 404
    )


def test_cap_free(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.free)
    for i in range(FREE_NOTES_CAP):
        _create(client, token, titulo=f"n{i}")
    resp = client.post(
        "/api/v1/notes", json={"titulo": "uno de mas", "contenido_md": "", "tags": []},
        headers=_auth(token),
    )
    assert resp.status_code == 422


def test_plan_full_sin_cap(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.full)
    for i in range(FREE_NOTES_CAP + 2):
        _create(client, token, titulo=f"n{i}")
    assert len(client.get("/api/v1/notes", headers=_auth(token)).json()) == FREE_NOTES_CAP + 2


def test_gating_export_e_import(client: TestClient, make_user: MakeUser) -> None:
    # free: CRUD sí, export a Word no (403)
    _free, token_free = make_user(plan=Plan.free)
    note = _create(client, token_free, titulo="A")
    export_free = client.get(
        f"/api/v1/notes/{note['id']}/export/docx", headers=_auth(token_free)
    )
    assert export_free.status_code == 403

    # basic: export sí, import Word no (403)
    _basic, token_basic = make_user(plan=Plan.basic)
    note_b = _create(client, token_basic, titulo="B")
    export_basic = client.get(
        f"/api/v1/notes/{note_b['id']}/export/docx", headers=_auth(token_basic)
    )
    assert export_basic.status_code == 200
    assert (
        client.post(
            "/api/v1/notes/import/docx/confirm",
            json={"notes": []},
            headers=_auth(token_basic),
        ).status_code
        == 403
    )


def test_endpoints_requieren_auth(client: TestClient) -> None:
    assert client.get("/api/v1/notes").status_code == 401  # HTTPBearer sin credenciales
