from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from app.models import User

MakeUser = Callable[..., tuple[User, str]]

MES = "2026-07"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _put(client: TestClient, token: str, mes: str, datos: dict[str, Any]) -> dict[str, Any]:
    resp = client.put(f"/api/v1/months/{mes}", json=datos, headers=_auth(token))
    assert resp.status_code == 200, resp.text
    return dict(resp.json())


def test_get_unknown_month_returns_empty(client: TestClient, make_user: MakeUser) -> None:
    """Como getMonthData del legacy: navegar a un mes sin datos no es un 404."""
    _u, token = make_user()
    resp = client.get(f"/api/v1/months/{MES}", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["mes"] == MES
    assert body["datos"]["saved"] is False
    assert body["datos"]["topics"] == []
    assert body["datos"]["hvol"] is None


def test_put_and_get_roundtrip(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _put(
        client,
        token,
        MES,
        {
            "hvol": 60,
            "hest": 8,
            "hvol_real": 42.5,
            "hest_real": 5,
            "manos_obj": 30000,
            "topics": [{"texto": "3-bet pots en posicion", "done": True}],
            "rutina": [{"texto": "Warmup antes de cada sesion", "done": False}],
            "saved": True,
            "revisiones": [],
        },
    )

    datos = client.get(f"/api/v1/months/{MES}", headers=_auth(token)).json()["datos"]
    assert datos["hvol"] == 60
    assert datos["hvol_real"] == 42.5
    assert datos["manos_obj"] == 30000
    assert datos["topics"] == [{"texto": "3-bet pots en posicion", "done": True}]
    assert datos["saved"] is True


def test_put_is_idempotent_upsert(client: TestClient, make_user: MakeUser) -> None:
    """Re-guardar el mismo mes actualiza la fila; no crea una segunda."""
    _u, token = make_user()
    _put(client, token, MES, {"hvol": 60, "saved": True})
    _put(client, token, MES, {"hvol": 80, "saved": True})

    listed = client.get("/api/v1/months", headers=_auth(token)).json()
    assert len(listed) == 1
    assert listed[0]["datos"]["hvol"] == 80


def test_empty_string_becomes_none(client: TestClient, make_user: MakeUser) -> None:
    """El legacy guarda '' cuando el input está vacío (ver mis-datos.json)."""
    _u, token = make_user()
    body = _put(client, token, MES, {"hvol": "", "hest": "", "saved": False})
    assert body["datos"]["hvol"] is None
    assert body["datos"]["hest"] is None


def test_tolerates_missing_keys(client: TestClient, make_user: MakeUser) -> None:
    """Los exports reales del legacy son anteriores a manos_obj y no lo traen."""
    _u, token = make_user()
    body = _put(client, token, MES, {"hvol": 60})
    assert body["datos"]["manos_obj"] is None
    assert body["datos"]["revisiones"] == []
    assert body["datos"]["saved"] is False


def test_put_rejects_bad_month_format(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    for mes in ["2026-13", "2026-7", "julio", "2026"]:
        resp = client.put(f"/api/v1/months/{mes}", json={}, headers=_auth(token))
        assert resp.status_code == 422, mes


def test_revisiones_accumulate(client: TestClient, make_user: MakeUser) -> None:
    """El legacy permite varias revisiones por mes (revisiones.push)."""
    _u, token = make_user()
    body = _put(
        client,
        token,
        MES,
        {
            "saved": True,
            "revisiones": [
                {
                    "fecha": "2026-07-31",
                    "bien": "Cumpli el volumen",
                    "fallo": "Poco estudio",
                    "ajuste": "Bloquear 2h los martes",
                    "celebrar": "Primer mes completo",
                }
            ],
        },
    )
    assert len(body["datos"]["revisiones"]) == 1
    assert body["datos"]["revisiones"][0]["bien"] == "Cumpli el volumen"


def test_list_months_orders_desc_and_filters_saved(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    _put(client, token, "2026-05", {"saved": True})
    _put(client, token, "2026-06", {"saved": False})  # sin guardar: fuera del Historial
    _put(client, token, "2026-07", {"saved": True})

    todos = client.get("/api/v1/months", headers=_auth(token)).json()
    assert [m["mes"] for m in todos] == ["2026-07", "2026-06", "2026-05"]

    guardados = client.get("/api/v1/months?saved_only=true", headers=_auth(token)).json()
    assert [m["mes"] for m in guardados] == ["2026-07", "2026-05"]


def test_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    _put(client, token_a, MES, {"hvol": 60, "saved": True})

    # B ve su propio mes vacío, no el de A.
    body = client.get(f"/api/v1/months/{MES}", headers=_auth(token_b)).json()
    assert body["datos"]["hvol"] is None
    assert client.get("/api/v1/months", headers=_auth(token_b)).json() == []

    # Y guardar el suyo no pisa el de A.
    _put(client, token_b, MES, {"hvol": 10, "saved": True})
    a_datos = client.get(f"/api/v1/months/{MES}", headers=_auth(token_a)).json()["datos"]
    assert a_datos["hvol"] == 60
