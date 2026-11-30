from fastapi.testclient import TestClient

from main import app


def test_metrics_response_contract():
    with TestClient(app) as client:
        response = client.get("/metrics")

    assert response.status_code == 200

    metrics = response.json()

    assert "total" in metrics
    assert "by_type" in metrics

    assert isinstance(metrics["total"], int)
    assert isinstance(metrics["by_type"], dict)
