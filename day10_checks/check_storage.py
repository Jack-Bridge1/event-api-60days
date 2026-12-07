
import boto3
import pytest

from botocore.exceptions import EndpointConnectionError
from fastapi import FastAPI
from fastapi.testclient import TestClient
from moto import mock_aws

import object_storage


@pytest.fixture
def client(monkeypatch):
    with mock_aws():
        s3 = boto3.client(
            "s3",
            region_name="us-east-1",
            aws_access_key_id="testing",
            aws_secret_access_key="testing",
        )

        s3.create_bucket(Bucket="event-artifacts")

        monkeypatch.setattr(
            object_storage,
            "BUCKET",
            "event-artifacts",
        )

        monkeypatch.setattr(
            object_storage,
            "make_s3_client",
            lambda: s3,
        )

        app = FastAPI()
        app.include_router(object_storage.router)

        with TestClient(app) as test_client:
            yield test_client


def test_object_lifecycle(client):
    upload = client.post(
        "/objects",
        files={
            "file": (
                "example.txt",
                b"Hello S3",
                "text/plain",
            )
        },
    )

    assert upload.status_code == 201

    key = upload.json()["key"]

    listing = client.get("/objects")

    assert listing.status_code == 200
    assert key in {
        obj["key"]
        for obj in listing.json()["objects"]
    }

    download = client.get(f"/objects/{key}")

    assert download.status_code == 200
    assert download.content == b"Hello S3"

    deletion = client.delete(f"/objects/{key}")
    assert deletion.status_code == 204

    missing = client.get(f"/objects/{key}")
    assert missing.status_code == 404


def test_large_file_is_rejected(client):
    payload = b"x" * (1024 * 1024 + 1)

    response = client.post(
        "/objects",
        files={"file": ("large.bin", payload)},
    )

    assert response.status_code == 413


def test_storage_outage_returns_503(
    client,
    monkeypatch,
):
    def disconnected():
        raise EndpointConnectionError(
            endpoint_url="http://moto:5000"
        )

    monkeypatch.setattr(
        object_storage,
        "make_s3_client",
        disconnected,
    )

    response = client.get("/objects")

    assert response.status_code == 503
