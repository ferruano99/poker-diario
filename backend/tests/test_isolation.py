from fastapi.testclient import TestClient


def _register(client: TestClient, email: str) -> str:
    resp = client.post(
        "/api/v1/auth/register", json={"email": email, "password": "password123"}
    )
    assert resp.status_code == 201
    token: str = resp.json()["access_token"]
    return token


def test_each_user_only_sees_own_profile(client: TestClient) -> None:
    token_a = _register(client, "a@example.com")
    token_b = _register(client, "b@example.com")

    me_a = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"}
    ).json()
    me_b = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token_b}"}
    ).json()

    assert me_a["email"] == "a@example.com"
    assert me_b["email"] == "b@example.com"
    assert me_a["id"] != me_b["id"]
