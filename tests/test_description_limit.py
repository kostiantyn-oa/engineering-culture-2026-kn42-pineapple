from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)

# Межа навмисно записана числом, а не імпортована з models.py: тест має
# падати, якщо хтось зніме або збільшить ліміт.
DESCRIPTION_LIMIT = 2000


def test_create_rejects_too_long_description():
    storage.clear()

    response = client.post(
        "/items",
        json={"title": "Річ", "description": "а" * (DESCRIPTION_LIMIT + 1)},
    )

    assert response.status_code == 422
    assert client.get("/items").json() == []


def test_create_accepts_description_at_limit():
    storage.clear()

    response = client.post(
        "/items",
        json={"title": "Річ", "description": "а" * DESCRIPTION_LIMIT},
    )

    assert response.status_code == 201


def test_update_rejects_too_long_description():
    storage.clear()
    item = client.post("/items", json={"title": "Річ"}).json()

    response = client.patch(
        f"/items/{item['id']}",
        json={"description": "а" * (DESCRIPTION_LIMIT + 1)},
    )

    assert response.status_code == 422
    assert client.get(f"/items/{item['id']}").json()["description"] == ""
