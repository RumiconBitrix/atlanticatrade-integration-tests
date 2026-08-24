import pytest

from tests.conftest import post_with_retry

pytestmark = pytest.mark.integration

VALID = {
    "name": "Ann",
    "email": "ann@example.com",
    "comment": "Need help with delivery",
}


def test_call_center_health(http_client):
    response = http_client.get("/api/call-center/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_inquiry(http_client):
    response = post_with_retry(
        http_client,
        "/api/call-center/inquiries",
        json={**VALID, "phone": "+79991234567"},
    )
    assert response.status_code == 201
    assert response.json() == {"ok": True}


def test_create_inquiry_without_phone(http_client):
    response = post_with_retry(http_client, "/api/call-center/inquiries", json=VALID)
    assert response.status_code == 201
    assert response.json() == {"ok": True}


def test_empty_comment_is_rejected(http_client):
    response = post_with_retry(
        http_client,
        "/api/call-center/inquiries",
        json={**VALID, "comment": "   "},
    )
    assert response.status_code == 422


def test_invalid_email_is_rejected(http_client):
    response = post_with_retry(
        http_client,
        "/api/call-center/inquiries",
        json={**VALID, "email": "not-an-email"},
    )
    assert response.status_code == 422
