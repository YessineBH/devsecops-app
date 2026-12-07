import pytest

import app as app_module


@pytest.fixture
def client():
    # Start every test with an empty task list
    app_module.tasks.clear()
    app_module.next_id = 1
    return app_module.app.test_client()


def test_home(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.get_json()


def test_health(client):
    response = client.get("/health")
    assert response.get_json() == {"status": "UP"}


def test_create_and_list_tasks(client):
    response = client.post("/tasks", json={"title": "Learn GitHub Actions"})
    assert response.status_code == 201
    assert response.get_json() == {"id": 1, "title": "Learn GitHub Actions", "done": False}

    response = client.get("/tasks")
    assert len(response.get_json()) == 1


def test_create_task_without_title(client):
    response = client.post("/tasks", json={})
    assert response.status_code == 400


def test_get_task(client):
    client.post("/tasks", json={"title": "Scan with Trivy"})
    assert client.get("/tasks/1").status_code == 200
    assert client.get("/tasks/99").status_code == 404


def test_complete_task(client):
    client.post("/tasks", json={"title": "Run Gitleaks"})
    response = client.put("/tasks/1/done")
    assert response.get_json()["done"] is True
    assert client.put("/tasks/99/done").status_code == 404


def test_delete_task(client):
    client.post("/tasks", json={"title": "Check SonarCloud"})
    assert client.delete("/tasks/1").status_code == 204
    assert client.delete("/tasks/1").status_code == 404


def test_metrics_endpoint(client):
    client.get("/")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"flask_http_request_total" in response.data
