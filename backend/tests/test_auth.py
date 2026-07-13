from fastapi.testclient import TestClient


def test_register_returns_tokens(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": "new@example.com", "password": "password123"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]


def test_register_duplicate_email_conflicts(client: TestClient) -> None:
    payload = {"email": "dup@example.com", "password": "password123"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 409


def test_login_ok_and_me(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "log@example.com", "password": "password123"},
    )
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "log@example.com", "password": "password123"},
    )
    assert resp.status_code == 200
    access = resp.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me.status_code == 200
    assert me.json()["email"] == "log@example.com"
    assert me.json()["plan"] == "free"
    assert me.json()["role"] == "user"


def test_login_wrong_password_unauthorized(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "wp@example.com", "password": "password123"},
    )
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "wp@example.com", "password": "wrong-password"},
    )
    assert resp.status_code == 401


def test_refresh_issues_new_access(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "rf@example.com", "password": "password123"},
    ).json()
    resp = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": reg["refresh_token"]}
    )
    assert resp.status_code == 200
    assert resp.json()["access_token"]


def test_refresh_rejects_access_token(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "rf2@example.com", "password": "password123"},
    ).json()
    # Pasar el access token donde se espera un refresh token debe fallar.
    resp = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": reg["access_token"]}
    )
    assert resp.status_code == 401


def test_me_requires_auth(client: TestClient) -> None:
    # Sin cabecera Authorization → 401 (no autenticado).
    assert client.get("/api/v1/auth/me").status_code == 401
