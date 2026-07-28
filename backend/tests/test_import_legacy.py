"""Tests de `POST /import/legacy` (slice 7, spec §11).

El fixture `fixtures/legacy_export.json` es el volcado real del localStorage del
usuario (con `poker_diario_v2` como string). Los totales esperados se **derivan
del propio fixture** (no se fijan a mano) y se comparan contra el resumen del
endpoint; además se verifica que importar dos veces no duplica.
"""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.models import User

MakeUser = Callable[..., tuple[User, str]]

FIXTURE = Path(__file__).parent / "fixtures" / "legacy_export.json"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _load_dump() -> dict[str, Any]:
    dump: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return dump


def _expected_counts(dump: dict[str, Any]) -> dict[str, int]:
    """Cuenta esperada por entidad, calculada directamente del volcado legacy."""
    inner = json.loads(dump["poker_diario_v2"])
    dias = inner.get("dias", {})
    sessions = sum(len(v) for v in dias.values())
    habits = 0
    cooldowns = 0
    for day in dias.values():
        for s in day:
            cool = s.get("cool", {})
            habits += (
                len(s.get("mental", []))
                + len(s.get("estudio", []))
                + len(cool.get("extra", []))
            )
            if any(
                (
                    cool.get("rating"),
                    cool.get("energy"),
                    cool.get("bien"),
                    cool.get("error"),
                    cool.get("manana"),
                )
            ):
                cooldowns += 1
    blocks = sum(
        len(b) for wk in inner.get("cal", {}).values() for b in wk.values()
    )
    dirs = inner.get("dirs", {})
    return {
        "dias": len(dias),
        "sessions": sessions,
        "session_habits": habits,
        "cooldowns": cooldowns,
        "months": len(inner.get("mes", {})),
        "mejoras": len(inner.get("mejoras", [])),
        "direction_items": len(dirs.get("items", [])),
        "direction_snapshots": len(dirs.get("snapshots", [])),
        "pt4": len(inner.get("pt4", {})),
        "estudio_horas": len(inner.get("estudio_horas", {})),
        "weekly_blocks": blocks,
        "rest_days": len([k for k, v in inner.get("descanso", {}).items() if v]),
        "frases": len(inner.get("frases", [])),
    }


def test_import_matches_fixture_totals(
    client: TestClient, make_user: MakeUser
) -> None:
    _u, token = make_user()
    dump = _load_dump()
    resp = client.post("/api/v1/import/legacy", json=dump, headers=_auth(token))
    assert resp.status_code == 200, resp.text
    summary = resp.json()
    expected = _expected_counts(dump)
    for key, value in expected.items():
        assert summary[key] == value, f"{key}: {summary[key]} != {value}"


def test_import_is_idempotent(client: TestClient, make_user: MakeUser) -> None:
    """Reimportar el mismo volcado no duplica: los conteos no cambian."""
    _u, token = make_user()
    dump = _load_dump()
    first = client.post("/api/v1/import/legacy", json=dump, headers=_auth(token))
    assert first.status_code == 200, first.text
    second = client.post("/api/v1/import/legacy", json=dump, headers=_auth(token))
    assert second.status_code == 200, second.text
    assert first.json() == second.json()


def test_import_is_isolated_per_user(
    client: TestClient, make_user: MakeUser
) -> None:
    """El import de A no aparece en el resumen de B (multiusuario, invariante duro)."""
    _a, token_a = make_user()
    _b, token_b = make_user()
    dump = _load_dump()
    client.post("/api/v1/import/legacy", json=dump, headers=_auth(token_a))

    # B importa un volcado vacío: no debe ver nada de A.
    empty = {"poker_diario_v2": json.dumps({})}
    resp = client.post("/api/v1/import/legacy", json=empty, headers=_auth(token_b))
    assert resp.status_code == 200, resp.text
    assert all(v == 0 for v in resp.json().values())


def test_invalid_dump_returns_422(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.post(
        "/api/v1/import/legacy",
        json={"poker_diario_v2": "{not valid json"},
        headers=_auth(token),
    )
    assert resp.status_code == 422


def test_requires_auth(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/import/legacy", json={"poker_diario_v2": "{}"}
    )
    assert resp.status_code == 401
