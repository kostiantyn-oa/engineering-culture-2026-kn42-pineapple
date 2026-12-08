from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


def test_unknown_status_is_rejected():
    storage.clear()

    assert client.get("/items?status=lost").status_code == 422


def test_filter_and_sort_work_together():
    storage.clear()
    client.post("/items", json={"title": "Перша нова", "status": "new"})
    client.post("/items", json={"title": "Готова", "status": "done"})
    client.post("/items", json={"title": "Друга нова", "status": "new"})

    response = client.get("/items?status=new&sort=-created_at")

    assert [item["title"] for item in response.json()] == ["Друга нова", "Перша нова"]
