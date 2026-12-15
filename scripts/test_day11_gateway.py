
import json
import urllib.error
import urllib.request

from urllib.request import urlopen

import os

BASE = os.getenv(
    "GATEWAY_TEST_URL",
    "http://127.0.0.1:8080",
)


def get(path):
    with urllib.request.urlopen(
        f"{BASE}{path}",
        timeout=10,
    ) as response:
        return (
            response.status,
            dict(response.headers),
            response.read(),
        )


def test_gateway_health():
    status, headers, body = get(
        "/gateway-health"
    )

    assert status == 200
    assert body.strip() == b"gateway-ok"
    assert headers.get("X-Gateway") == "day11-nginx"


def test_fastapi_health():
    status, headers, _ = get("/health")

    assert status == 200
    assert headers.get("X-Gateway") == "day11-nginx"
    # assert headers.get("X-Request-ID")
    headers_by_name = {name.lower(): value for name, value in headers.items()}
    assert headers_by_name.get("x-request-id"), (
        f"Missing or empty X-Request-ID. Header names: {sorted(headers_by_name)}"
)


def test_swagger_and_openapi():
    status, _, _ = get("/docs")
    assert status == 200

    status, _, body = get("/openapi.json")
    assert status == 200

    schema = json.loads(body)
    assert "paths" in schema
    assert "/events" in schema["paths"]


def test_metrics_contract():
    status, _, body = get("/metrics")

    assert status == 200

    metrics = json.loads(body)

    assert "total" in metrics
    assert "by_type" in metrics


def test_second_backend():
    status, _, body = get("/whoami/")

    assert status == 200
    assert b"Hostname:" in body


def test_internal_metrics_are_blocked():
    try:
        get("/internal/metrics")
    except urllib.error.HTTPError as exc:
        assert exc.code == 404
    else:
        raise AssertionError(
            "Internal metrics should be blocked"
        )

def test_versioned_routes():
    base_url = BASE

    for path in ("/health", "/metrics"):
        with urlopen(f"{base_url}{path}", timeout=10) as original:
            assert original.status == 200
            expected = json.load(original)

        with urlopen(f"{base_url}/v1{path}", timeout=10) as versioned:
            assert versioned.status == 200
            assert json.load(versioned) == expected

if __name__ == "__main__":
    test_gateway_health()
    test_fastapi_health()
    test_swagger_and_openapi()
    test_metrics_contract()
    test_second_backend()
    test_internal_metrics_are_blocked()
    test_versioned_routes()

    print("All Day 11 gateway checks passed.")
