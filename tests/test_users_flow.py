from uuid import uuid4

import pytest

pytestmark = pytest.mark.integration


def test_list_users_authenticated(http_client, auth_tokens):
    response = http_client.get(
        "/api/users/",
        headers={"Authorization": f"Bearer {auth_tokens['access_token']}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0


def test_register_user(http_client):
    unique = uuid4().hex
    response = http_client.post(
        "/api/users/",
        json={
            "username": f"user_{unique}",
            "email": f"user_{unique}@gmail.com",
            "first_name": "Test",
            "last_name": "User",
            "password": "password123",
            "is_admin": False,
            "is_blocked": False,
            "role_ids": [1],
        },
    )
    assert response.status_code == 200


def test_list_users_unauthorized(http_client):
    response = http_client.get("/api/users/")
    assert response.status_code == 401
