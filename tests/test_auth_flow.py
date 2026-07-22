import pytest

pytestmark = pytest.mark.integration


def test_login_success(http_client):
    response = http_client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "password"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access-token" in data
    assert "refresh-token" in data


def test_me_with_token(http_client, auth_tokens):
    response = http_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {auth_tokens['access_token']}"},
    )
    assert response.status_code == 200
    assert response.json()["username"] == "admin"


def test_refresh_token(http_client, auth_tokens):
    response = http_client.post(
        "/api/auth/refresh",
        params={"refresh_token": auth_tokens["refresh_token"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access-token" in data
    assert "refresh-token" in data


def test_login_invalid_password(http_client):
    response = http_client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "wrong-password"},
    )
    assert response.status_code in (401, 403, 422)


def test_me_without_token(http_client):
    response = http_client.get("/api/auth/me")
    assert response.status_code == 401
