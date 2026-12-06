from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


def _create_item() -> int:
    storage.clear()
    created = client.post(
        "/items",
        json={"title": "Синій рюкзак", "description": "Біля входу до читальної зали"},
    )
    return created.json()["id"]


def test_patch_changes_given_fields():
    item_id = _create_item()

    response = client.patch(
        f"/items/{item_id}",
        json={"title": "Синій рюкзак з брелоком", "description": "Лежав на лавці"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Синій рюкзак з брелоком"
    assert response.json()["description"] == "Лежав на лавці"


def test_patch_status_only_keeps_other_fields():
    item_id = _create_item()

    response = client.patch(f"/items/{item_id}", json={"status": "done"})

    assert response.status_code == 200
    body = client.get(f"/items/{item_id}").json()
    assert body["status"] == "done"
    assert body["title"] == "Синій рюкзак"
    assert body["description"] == "Біля входу до читальної зали"


def test_patch_unknown_id_returns_404():
    storage.clear()

    response = client.patch("/items/999", json={"status": "done"})

    assert response.status_code == 404
