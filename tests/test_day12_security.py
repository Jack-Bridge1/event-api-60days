
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import security


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(security.router)
    return TestClient(app)


@pytest.fixture
def make_token(monkeypatch):
    secret = "unit-test-signing-key-" + "x" * 48

    monkeypatch.setattr(
        security,
        "load_signing_secret",
        lambda: secret,
    )

    def create(
        scope="reports:read",
        expires_in=15,
        audience="event-api",
    ):
        now = datetime.now(timezone.utc)

        claims = {
            "sub": "test-user",
            "iss": "event-api-study",
            "aud": audience,
            "scope": scope,
            "iat": now - timedelta(seconds=10),
            "exp": now + timedelta(
                minutes=expires_in
            ),
        }

        return jwt.encode(
            claims,
            secret,
            algorithm="HS256",
        )

    return create


def auth_header(token):
    return {
        "Authorization": f"Bearer {token}"
    }


def test_missing_token_returns_401(client):
    response = client.get("/secure/reports")
    assert response.status_code == 401, response.text 


def test_invalid_token_returns_401(client, make_token):
    response = client.get(
        "/secure/reports",
        headers=auth_header("invalid-token"),
    )
    assert response.status_code == 401, response.text


def test_expired_token_returns_401(
    client,
    make_token,
):
    response = client.get(
        "/secure/reports",
        headers=auth_header(
            make_token(expires_in=-1)
        ),
    )
    assert response.status_code == 401


def test_wrong_audience_returns_401(
    client,
    make_token,
):
    response = client.get(
        "/secure/reports",
        headers=auth_header(
            make_token(audience="other-service")
        ),
    )
    assert response.status_code == 401


def test_insufficient_permission_returns_403(
    client,
    make_token,
):
    response = client.get(
        "/secure/reports",
        headers=auth_header(
            make_token(scope="reports:write")
        ),
    )
    assert response.status_code == 403


def test_authorized_request_returns_200(
    client,
    make_token,
):
    response = client.get(
        "/secure/reports",
        headers=auth_header(make_token()),
    )

    assert response.status_code == 200
    assert response.json()["subject"] == "test-user"
    assert (
        response.json()["permission"]
        == "reports:read"
    )
