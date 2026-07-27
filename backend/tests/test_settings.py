from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User

MakeUser = Callable[..., tuple[User, str]]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_defaults_when_empty(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.get("/api/v1/me/settings", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json() == {
        "dark_mode": False,
        "dir_porque": "",
        "dismissed_month_alerts": [],
    }


def test_put_merges_only_sent_keys(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    client.put("/api/v1/me/settings", json={"dark_mode": True}, headers=_auth(token))
    resp = client.put(
        "/api/v1/me/settings", json={"dir_porque": "Libertad"}, headers=_auth(token)
    )
    # dark_mode sigue puesto aunque este PUT no lo mandara.
    assert resp.json() == {
        "dark_mode": True,
        "dir_porque": "Libertad",
        "dismissed_month_alerts": [],
    }


def test_put_does_not_wipe_server_owned_keys(
    client: TestClient, make_user: MakeUser, db: Session
) -> None:
    """`settings` comparte columna con el streak: el merge no debe borrarlo."""
    user, token = make_user()
    user.settings = {"streak": 5, "last_streak": "2026-07-15"}
    db.commit()

    client.put("/api/v1/me/settings", json={"dark_mode": True}, headers=_auth(token))

    db.refresh(user)
    assert user.settings["streak"] == 5
    assert user.settings["last_streak"] == "2026-07-15"
    assert user.settings["dark_mode"] is True


def test_streak_not_writable_via_settings(
    client: TestClient, make_user: MakeUser, db: Session
) -> None:
    """El streak lo calcula el servidor; mandarlo en el PUT no lo cambia."""
    user, token = make_user()
    user.settings = {"streak": 3}
    db.commit()

    client.put(
        "/api/v1/me/settings", json={"streak": 999, "dark_mode": True}, headers=_auth(token)
    )

    db.refresh(user)
    assert user.settings["streak"] == 3


def test_dismissed_month_alerts_roundtrip(client: TestClient, make_user: MakeUser) -> None:
    _u, token = make_user()
    resp = client.put(
        "/api/v1/me/settings",
        json={"dismissed_month_alerts": ["2026-06", "2026-07"]},
        headers=_auth(token),
    )
    assert resp.json()["dismissed_month_alerts"] == ["2026-06", "2026-07"]


def test_isolation(client: TestClient, make_user: MakeUser) -> None:
    _a, token_a = make_user()
    _b, token_b = make_user()
    client.put("/api/v1/me/settings", json={"dark_mode": True}, headers=_auth(token_a))

    assert (
        client.get("/api/v1/me/settings", headers=_auth(token_b)).json()["dark_mode"] is False
    )
