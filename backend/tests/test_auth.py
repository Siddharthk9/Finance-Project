"""Tests for authentication, JWT protection, profile management, and logout."""

from tests.conftest import register_and_get_headers


def test_register_login_profile_and_logout(client):
    # Unauthenticated access should fail
    assert client.get("/api/auth/me").status_code == 401

    # Register
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Aarav Mehta",
            "email": "aarav@example.com",
            "password": "Password123!",
            "currency": "INR",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "aarav@example.com"
    assert "access_token" in data

    # Duplicate email should return 409
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Aarav Duplicate",
            "email": "aarav@example.com",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login
    login = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Profile update
    upd = client.put(
        "/api/auth/me",
        headers=headers,
        json={"full_name": "Aarav M.", "monthly_budget_limit": 45000, "theme_preference": "light"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Aarav M."
    assert upd.json()["monthly_budget_limit"] == 45000

    # Password update
    pwd = client.put(
        "/api/auth/password",
        headers=headers,
        json={"current_password": "Password123!", "new_password": "NewPassword456!"},
    )
    assert pwd.status_code == 200

    # Logout revokes token
    logout = client.post("/api/auth/logout", headers=headers)
    assert logout.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401
