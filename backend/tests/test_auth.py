"""Authentication and RBAC tests."""


def test_register_login_refresh_and_rbac(client):
    reg = client.post(
        "/api/auth/register",
        json={"email": "tester@trademind.ai", "full_name": "Test Quant", "password": "StrongPassword123"},
    )
    assert reg.status_code == 201, reg.text
    assert reg.json()["role"] == "user"

    login = client.post(
        "/api/auth/login",
        json={"email": "tester@trademind.ai", "password": "StrongPassword123"},
    )
    assert login.status_code == 200
    tokens = login.json()
    assert "access_token" in tokens and "refresh_token" in tokens

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "tester@trademind.ai"

    # Standard user must be denied admin endpoints
    adm_denied = client.get("/api/admin/users", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert adm_denied.status_code == 403

    # Refresh token flow
    ref = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert ref.status_code == 200
    assert "access_token" in ref.json()

    # Admin login succeeds on admin endpoints
    adm_login = client.post(
        "/api/auth/login",
        json={"email": "admin@trademind.ai", "password": "Admin123!"},
    )
    assert adm_login.status_code == 200
    adm_token = adm_login.json()["access_token"]
    adm_users = client.get("/api/admin/users", headers={"Authorization": f"Bearer {adm_token}"})
    assert adm_users.status_code == 200
    assert len(adm_users.json()) >= 2
