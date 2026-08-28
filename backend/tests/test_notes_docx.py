from collections.abc import Callable
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app.models import Plan, User
from app.services import notes_docx

MakeUser = Callable[..., tuple[User, str]]
FIXTURE = Path(__file__).parent / "fixtures" / "ejemplo.docx"
DOCX_MEDIA = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _core(md: str) -> str:
    """Núcleo comparable: sin líneas en blanco ni tablas (spec §7, decisión de slice)."""
    return "\n".join(
        line for line in md.split("\n") if line.strip() and not line.strip().startswith("|")
    )


def _upload(
    client: TestClient, token: str, data: bytes, name: str = "ejemplo.docx"
) -> httpx.Response:
    resp: httpx.Response = client.post(
        "/api/v1/notes/import/docx",
        files={"file": (name, data, DOCX_MEDIA)},
        headers=_auth(token),
    )
    return resp


def test_import_preview_fixture(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.full)
    resp = _upload(client, token, FIXTURE.read_bytes())
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert len(body["notes"]) == 1
    note = body["notes"][0]
    assert note["titulo"] == "Rangos de apertura"
    md = note["contenido_md"]
    assert "## Introducción" in md
    assert "### Por posición" in md
    assert "- UTG: rango tight." in md
    assert "1. Ajustar contra 3-bets:" in md
    assert "**2.5bb**" in md
    assert "*posiciones tempranas*" in md
    assert "| Posición | Rango |" in md  # tabla soportada


def test_import_confirm_persiste(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.full)
    preview = _upload(client, token, FIXTURE.read_bytes()).json()
    resp = client.post(
        "/api/v1/notes/import/docx/confirm",
        json={"notes": preview["notes"]},
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    created = resp.json()
    assert len(created) == 1
    assert created[0]["source"] == "docx_import"
    listed = client.get("/api/v1/notes", headers=_auth(token)).json()
    assert listed[0]["titulo"] == "Rangos de apertura"


def test_roundtrip_core_igual(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.full)
    # Importar el fixture y persistir.
    preview = _upload(client, token, FIXTURE.read_bytes()).json()
    original = preview["notes"][0]
    created = client.post(
        "/api/v1/notes/import/docx/confirm", json={"notes": preview["notes"]}, headers=_auth(token)
    ).json()[0]

    # Exportar ese apunte a Word y reimportarlo.
    export = client.get(f"/api/v1/notes/{created['id']}/export/docx", headers=_auth(token))
    assert export.status_code == 200
    assert export.headers["content-type"] == DOCX_MEDIA
    reimport = _upload(client, token, export.content, name="reexport.docx").json()

    assert len(reimport["notes"]) == 1
    again = reimport["notes"][0]
    assert again["titulo"] == original["titulo"]
    assert _core(again["contenido_md"]) == _core(original["contenido_md"])


def test_export_compilado_por_tag(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.full)
    for titulo in ("A", "B"):
        client.post(
            "/api/v1/notes",
            json={"titulo": titulo, "contenido_md": "cuerpo", "tags": ["pre"]},
            headers=_auth(token),
        )
    client.post(
        "/api/v1/notes",
        json={"titulo": "C", "contenido_md": "x", "tags": ["post"]},
        headers=_auth(token),
    )
    resp = client.get("/api/v1/notes/export/docx?tag=pre", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.headers["content-type"] == DOCX_MEDIA
    # El .docx compilado contiene A y B (ambos H1), no C.
    notes, _ = notes_docx.parse_docx(resp.content, fallback_title="X")
    titulos = {n.titulo for n in notes}
    assert "A" in titulos and "B" in titulos and "C" not in titulos


def test_export_sin_apuntes_404(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.full)
    assert client.get("/api/v1/notes/export/docx?tag=nada", headers=_auth(token)).status_code == 404


def test_import_archivo_invalido_400(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.full)
    resp = _upload(client, token, b"esto no es un docx", name="malo.docx")
    assert resp.status_code == 400


def test_import_demasiado_grande_413(client: TestClient, make_user: MakeUser) -> None:
    _user, token = make_user(plan=Plan.full)
    resp = _upload(client, token, b"0" * (notes_docx.MAX_DOCX_BYTES + 1))
    assert resp.status_code == 413
