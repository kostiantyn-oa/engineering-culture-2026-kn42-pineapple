from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


def _create_item() -> int:
    storage.clear()
    created = client.post("/items", json={"title": "Чорна парасолька"})
    return created.json()["id"]


def test_delete_removes_item_from_list():
    item_id = _create_item()

    response = client.delete(f"/items/{item_id}")

    assert response.status_code == 204
    assert client.get("/items").json() == []


def test_deleted_item_is_not_readable():
    item_id = _create_item()
    client.delete(f"/items/{item_id}")

    assert client.get(f"/items/{item_id}").status_code == 404


def test_repeated_delete_returns_404():
    item_id = _create_item()
    client.delete(f"/items/{item_id}")

    assert client.delete(f"/items/{item_id}").status_code == 404
