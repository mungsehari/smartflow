from fastapi.testclient import TestClient


def _register_and_login(client: TestClient, name: str, email: str, password: str) -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert reg.status_code == 201, reg.text

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    tokens = login.json()
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_health_check(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_login_refresh_and_me(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Hari User", "email": "hari@example.com", "password": "Password123!"},
    )
    assert reg.status_code == 201
    user_data = reg.json()
    assert user_data["email"] == "hari@example.com"
    assert "password" not in user_data
    assert "password_hash" not in user_data

    # Duplicate email should fail with 409
    dup = client.post(
        "/api/v1/auth/register",
        json={"name": "Hari Dup", "email": "hari@example.com", "password": "Password123!"},
    )
    assert dup.status_code == 409

    # Login
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "hari@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    tokens = login.json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]

    # /users/me without token should fail
    unauth = client.get("/api/v1/users/me")
    assert unauth.status_code == 401

    # /users/me with token should succeed
    me = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "hari@example.com"

    # Refresh token
    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]


def test_organization_creation_and_cross_org_isolation(client: TestClient) -> None:
    alice_headers = _register_and_login(client, "Alice", "alice@example.com", "Password123!")
    bob_headers = _register_and_login(client, "Bob", "bob@example.com", "Password123!")

    # Alice creates an organization
    create_org = client.post(
        "/api/v1/organizations",
        json={"name": "Acme Corp"},
        headers=alice_headers,
    )
    assert create_org.status_code == 201, create_org.text
    org = create_org.json()
    assert org["name"] == "Acme Corp"
    assert org["slug"] == "acme-corp"
    assert org["role"] == "OWNER"

    # Alice sees her org
    alice_orgs = client.get("/api/v1/organizations", headers=alice_headers)
    assert alice_orgs.status_code == 200
    assert len(alice_orgs.json()) == 1

    # Alice sees org details and members
    org_detail = client.get(f"/api/v1/organizations/{org['id']}", headers=alice_headers)
    assert org_detail.status_code == 200
    members = client.get(f"/api/v1/organizations/{org['id']}/members", headers=alice_headers)
    assert members.status_code == 200
    assert len(members.json()) == 1
    assert members.json()[0]["role"] == "OWNER"

    # Bob has no orgs and MUST be blocked from accessing Alice's org
    bob_orgs = client.get("/api/v1/organizations", headers=bob_headers)
    assert bob_orgs.status_code == 200
    assert bob_orgs.json() == []

    bob_get_alice_org = client.get(f"/api/v1/organizations/{org['id']}", headers=bob_headers)
    assert bob_get_alice_org.status_code == 403

    bob_get_alice_members = client.get(
        f"/api/v1/organizations/{org['id']}/members", headers=bob_headers
    )
    assert bob_get_alice_members.status_code == 403
