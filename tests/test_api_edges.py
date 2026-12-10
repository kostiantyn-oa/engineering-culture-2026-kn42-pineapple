"""Інтеграційні тести ендпойнтів: запит у сервіс і відповідь із нього."""

from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


def test_unknown_item_id_gives_404():
    storage.clear()

    response = client.get("/items/999")

    assert response.status_code == 404


def test_empty_title_is_rejected_with_422_and_nothing_is_saved():
    storage.clear()

    response = client.post("/items", json={"title": ""})

    assert response.status_code == 422
    assert client.get("/items").json() == []


def test_title_longer_than_200_characters_is_rejected():
    storage.clear()

    response = client.post("/items", json={"title": "а" * 201})

    assert response.status_code == 422


def test_patch_of_unknown_item_gives_404_and_does_not_create_it():
    storage.clear()

    response = client.patch("/items/5", json={"status": "done"})

    assert response.status_code == 404
    assert client.get("/items").json() == []
