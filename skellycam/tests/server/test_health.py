"""Tests for the health and root endpoints."""
import pytest
from fastapi.testclient import TestClient

from skellycam.app import create_fastapi_app
from skellycam.core.ipc.process_management.managed_worker import WorkerMode
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry


@pytest.fixture()
def product_client(mock_global_kill_flag, logging_runtime):
    """The app of the product. No `with`: the lifespan (camera groups, device notifier, telemetry) does not run."""
    registry = WorkerRegistry(global_kill_flag=mock_global_kill_flag, worker_mode=WorkerMode.THREAD)
    return TestClient(create_fastapi_app(global_kill_flag=mock_global_kill_flag, worker_registry=registry))


class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["alive"] is True
        assert isinstance(body["pid"], int)

    def test_root_redirects_to_docs(self, product_client):
        response = product_client.get("/", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == "/docs"

    def test_favicon_returns_200(self, product_client):
        response = product_client.get("/favicon.ico")
        assert response.status_code == 200
        assert response.content[:4] == b"\x00\x00\x01\x00"  # the header of an ICO file
