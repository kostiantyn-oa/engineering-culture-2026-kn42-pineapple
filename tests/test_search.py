import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)

SCARVES = ["Зимовий шарф", "Шарф вовняний", "ШАРФ синій"]


def _seed() -> None:
    storage.clear()
    client.post("/items", json={"title": "Зимовий шарф", "status": "new"})
    client.post("/items", json={"title": "Шарф вовняний", "status": "done"})
    client.post("/items", json={"title": "ШАРФ синій", "status": "new"})
    client.post("/items", json={"title": "Рукавички", "status": "new"})


def _titles(response) -> list[str]:
    return sorted(item["title"] for item in response.json())


@pytest.mark.parametrize("query", ["шарф", "Шарф", "ШАРФ", "шАрФ"])
def test_search_matches_title_in_any_case(query):
    _seed()

    response = client.get("/items", params={"q": query})

    assert response.status_code == 200
    assert _titles(response) == sorted(SCARVES)


def test_search_works_together_with_status_filter():
    _seed()

    response = client.get("/items", params={"q": "шарф", "status": "new"})

    assert _titles(response) == sorted(["Зимовий шарф", "ШАРФ синій"])


def test_empty_query_returns_full_list():
    _seed()

    response = client.get("/items", params={"q": ""})

    assert response.status_code == 200
    assert len(response.json()) == 4


@pytest.mark.parametrize("query", [" ", "   "])
def test_blank_query_returns_full_list(query):
    _seed()

    response = client.get("/items", params={"q": query})

    assert response.status_code == 200
    assert len(response.json()) == 4


def test_spaces_around_query_are_ignored():
    _seed()

    response = client.get("/items", params={"q": "  шарф "})

    assert _titles(response) == sorted(SCARVES)


def test_search_without_matches_returns_empty_list():
    _seed()

    response = client.get("/items", params={"q": "парасолька"})

    assert response.status_code == 200
    assert response.json() == []
