from datetime import datetime, timedelta, timezone

import jwt
import pytest
from botocore.client import BaseClient
from botocore.exceptions import EndpointConnectionError
import security

SECURE_OBJECTS_URL = "/secure/objects"

@pytest.fixture
def local_s3_settings(monkeypatch):
    monkeypatch.setenv("S3_ENDPOINT_URL", "http://moto:5000")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")

@pytest.fixture
def test_signing_key(monkeypatch):
    secret = "unit-test-signing-key-" + "x" * 48
    monkeypatch.setattr(security, "load_signing_secret", lambda: secret)
    return secret


def make_token(key, permissions, *, expires_in=timedelta(minutes=5)):
    now = datetime.now(timezone.utc)
    claims = {
        "sub": "test-user",
        "iss": "event-api-study",
        "aud": "event-api",
        "scope": " ".join(permissions),
        "iat": now - timedelta(seconds=10),
        "exp": now + expires_in,
    }
    return jwt.encode(claims, key, algorithm="HS256")


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def s3_calls(monkeypatch):
    calls = []
    original = BaseClient._make_api_call

    def fake_s3_call(self, operation_name, api_params):
        if self.meta.service_model.service_name != "s3":
            return original(self, operation_name, api_params)

        calls.append(operation_name)
        return {"Contents": [], "IsTruncated": False, "KeyCount": 0}

    monkeypatch.setattr(BaseClient, "_make_api_call", fake_s3_call)
    return calls


def test_missing_token_returns_401(test_signing_key, client, s3_calls):
    response = client.get(SECURE_OBJECTS_URL)

    assert response.status_code == 401, response.text
    assert s3_calls == []


def test_invalid_token_returns_401(test_signing_key, client, s3_calls):
    response = client.get(
        SECURE_OBJECTS_URL,
        headers=auth_header("invalid-token"),
    )

    assert response.status_code == 401, response.text
    assert s3_calls == []


def test_expired_token_returns_401(test_signing_key, client, s3_calls):
    token = make_token(
        test_signing_key,
        ["objects:read"],
        expires_in=timedelta(hours=-1),
    )
    response = client.get(SECURE_OBJECTS_URL, headers=auth_header(token))

    assert response.status_code == 401, response.text
    assert s3_calls == []


def test_token_without_objects_read_returns_403(test_signing_key, client, s3_calls):
    token = make_token(test_signing_key, ["reports:read"])
    response = client.get(SECURE_OBJECTS_URL, headers=auth_header(token))

    assert response.status_code == 403, response.text
    assert s3_calls == []


def test_objects_read_returns_object_list(test_signing_key, client, s3_calls, local_s3_settings):
    token = make_token(test_signing_key, ["objects:read"])
    response = client.get(SECURE_OBJECTS_URL, headers=auth_header(token))

    assert response.status_code == 200, response.text
    assert "ListObjectsV2" in s3_calls

    # The two routes should return the same response for an empty bucket.
    public_response = client.get("/objects")
    assert public_response.status_code == 200, public_response.text
    assert response.json() == public_response.json()


def test_storage_unavailable_returns_503(test_signing_key, client, monkeypatch, local_s3_settings):
    original = BaseClient._make_api_call
    private_endpoint = "http://private-storage.example:5000"
    storage_calls = []

    def unavailable_s3_call(self, operation_name, api_params):
        if self.meta.service_model.service_name == "s3":
            storage_calls.append(operation_name)
            raise EndpointConnectionError(endpoint_url=private_endpoint)
        return original(self, operation_name, api_params)

    monkeypatch.setattr(BaseClient, "_make_api_call", unavailable_s3_call)
    token = make_token(test_signing_key, ["objects:read"])
    response = client.get(SECURE_OBJECTS_URL, headers=auth_header(token))

    assert storage_calls
    assert response.status_code == 503, response.text
    assert "private-storage.example" not in response.text