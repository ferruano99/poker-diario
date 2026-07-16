from collections.abc import Callable

from fastapi.testclient import TestClient

from app.models import User

MakeUser = Callable[..., tuple[User, str]]

# Formato del CSV de PT4: cabecera + filas "fecha","manos","horas" y una fila
# resumen final que debe ignorarse. Dos filas del mismo día se suman.
CSV = (
    '"Date","Hands","Time"\n'
    '"2026/07/10","1,234","2.50"\n'
    '"2026/07/10","500","1.00"\n'
    '"2026/07/11","800","1.75"\n'
    '"1 Days","2,534","5.25"\n'
)


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _import(client: TestClient, token: str, content: str = CSV) -> dict[str, int]:
    resp = client.post(
        "/api/v1/pt4/import", json={"content": content}, headers=_auth(token)
    )
    assert resp.status_code == 200
    result: dict[str, int] = resp.json()
    return result


def test_import_parses_and_sums(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    assert _import(client, token)["imported_days"] == 2

    rows = client.get("/api/v1/pt4", headers=_auth(token)).json()
    by_date = {r["fecha"]: r for r in rows}
    # 2.50 + 1.00 = 3.50 horas ; 1234 + 500 = 1734 manos
    assert by_date["2026-07-10"]["horas"] == 3.5
    assert by_date["2026-07-10"]["manos"] == 1734
    assert by_date["2026-07-11"]["horas"] == 1.75
    assert by_date["2026-07-11"]["manos"] == 800
    # La fila resumen "1 Days" no crea un día.
    assert "2026-07-12" not in by_date
    assert len(rows) == 2


def test_import_idempotent_per_file(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _import(client, token)
    _import(client, token)  # reimportar el mismo archivo no duplica
    rows = client.get("/api/v1/pt4", headers=_auth(token)).json()
    assert len(rows) == 2
    by_date = {r["fecha"]: r for r in rows}
    assert by_date["2026-07-10"]["horas"] == 3.5
    assert by_date["2026-07-10"]["manos"] == 1734


def test_import_untouched_days_survive(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _import(client, token)
    # Un segundo archivo con otro día no borra los anteriores.
    _import(client, token, '"Date","Hands","Time"\n"2026/07/12","300","0.75"\n')
    rows = client.get("/api/v1/pt4", headers=_auth(token)).json()
    assert {r["fecha"] for r in rows} == {"2026-07-10", "2026-07-11", "2026-07-12"}


def test_pt4_range_filter(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _import(client, token)
    rows = client.get(
        "/api/v1/pt4",
        params={"from": "2026-07-11", "to": "2026-07-11"},
        headers=_auth(token),
    ).json()
    assert [r["fecha"] for r in rows] == ["2026-07-11"]


def test_pt4_delete_day(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    _import(client, token)
    assert (
        client.delete("/api/v1/days/2026-07-10/pt4", headers=_auth(token)).status_code
        == 204
    )
    rows = client.get("/api/v1/pt4", headers=_auth(token)).json()
    assert [r["fecha"] for r in rows] == ["2026-07-11"]
    # Borrar un día inexistente → 404.
    assert (
        client.delete("/api/v1/days/2026-07-10/pt4", headers=_auth(token)).status_code
        == 404
    )


def test_pt4_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    _import(client, token_a)
    assert client.get("/api/v1/pt4", headers=_auth(token_b)).json() == []
    # B no puede borrar un día de A.
    assert (
        client.delete("/api/v1/days/2026-07-10/pt4", headers=_auth(token_b)).status_code
        == 404
    )


def test_import_ignores_invalid_rows(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    content = (
        '"Date","Hands","Time"\n'
        '"2026/07/10","abc","2.50"\n'  # manos no numéricas → ignorada
        '"not-a-date","100","1.0"\n'  # fecha inválida → ignorada
        '"2026/07/11","800","1.75"\n'
    )
    assert _import(client, token, content)["imported_days"] == 1
    rows = client.get("/api/v1/pt4", headers=_auth(token)).json()
    assert [r["fecha"] for r in rows] == ["2026-07-11"]


# ── Horas de estudio ──
def test_estudio_horas_put_get(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.put(
        "/api/v1/days/2026-07-10/estudio-horas",
        json={"horas": 2.5},
        headers=_auth(token),
    )
    assert resp.status_code == 200
    assert resp.json()["horas"] == 2.5

    got = client.get("/api/v1/days/2026-07-10/estudio-horas", headers=_auth(token))
    assert got.json()["horas"] == 2.5


def test_estudio_horas_null_before_set(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    got = client.get("/api/v1/days/2026-07-10/estudio-horas", headers=_auth(token))
    assert got.status_code == 200
    assert got.json()["horas"] is None


def test_estudio_horas_null_deletes(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    client.put(
        "/api/v1/days/2026-07-10/estudio-horas",
        json={"horas": 3.0},
        headers=_auth(token),
    )
    # Guardar null borra el dato (input vacío en el legacy).
    resp = client.put(
        "/api/v1/days/2026-07-10/estudio-horas",
        json={"horas": None},
        headers=_auth(token),
    )
    assert resp.json()["horas"] is None
    got = client.get("/api/v1/days/2026-07-10/estudio-horas", headers=_auth(token))
    assert got.json()["horas"] is None


def test_estudio_horas_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    client.put(
        "/api/v1/days/2026-07-10/estudio-horas",
        json={"horas": 4.0},
        headers=_auth(token_a),
    )
    got = client.get("/api/v1/days/2026-07-10/estudio-horas", headers=_auth(token_b))
    assert got.json()["horas"] is None


def test_estudio_horas_range(client: TestClient, make_user: MakeUser) -> None:
    """Rango que usa la vista Mes para acumular las horas del mes."""
    _u, token = make_user()
    for fecha, horas in [
        ("2026-06-30", 1.0),  # mes anterior: fuera
        ("2026-07-01", 2.0),
        ("2026-07-15", 3.5),
        ("2026-08-01", 9.0),  # mes siguiente: fuera
    ]:
        client.put(
            f"/api/v1/days/{fecha}/estudio-horas",
            json={"horas": horas},
            headers=_auth(token),
        )

    rows = client.get(
        "/api/v1/estudio-horas?from=2026-07-01&to=2026-07-31", headers=_auth(token)
    ).json()
    assert [(r["fecha"], r["horas"]) for r in rows] == [
        ("2026-07-01", 2.0),
        ("2026-07-15", 3.5),
    ]


def test_estudio_horas_range_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    client.put(
        "/api/v1/days/2026-07-10/estudio-horas", json={"horas": 4.0}, headers=_auth(token_a)
    )
    assert client.get("/api/v1/estudio-horas", headers=_auth(token_b)).json() == []
