import csv
import io

import pytest
from fastapi.testclient import TestClient

from app import reports
from app.main import app
from app.reports import build_csv
from app.storage import storage

client = TestClient(app)


@pytest.fixture(autouse=True)
def export_dir(tmp_path, monkeypatch):
    """Чисте сховище і тека експорту в тимчасовому каталозі, а не в корені проєкту."""
    storage.clear()
    target = tmp_path / "exports"
    monkeypatch.setattr(reports, "EXPORT_DIR", str(target))
    return target


def parse(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text)))


def test_summary_counts_statuses():
    client.post("/items", json={"title": "Перший"})
    client.post("/items", json={"title": "Другий"})

    assert client.get("/reports/summary").json()["new"] == 2


def test_build_csv_has_header_and_a_row_per_item():
    client.post("/items", json={"title": "Перший"})
    client.post("/items", json={"title": "Другий"})

    rows = parse(build_csv(storage.list_all()))

    assert rows[0] == list(reports.FIELDS)
    assert [row[1] for row in rows[1:]] == ["Перший", "Другий"]


def test_build_csv_keeps_comma_and_quotes_inside_title():
    title = 'Шарф, "зимовий"'
    client.post("/items", json={"title": title})

    rows = parse(build_csv(storage.list_all()))

    assert len(rows) == 2
    assert rows[1][1] == title


def test_export_returns_created_item_as_csv():
    client.post("/items", json={"title": "Заявка, з комою"})

    response = client.get("/reports/export.csv")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert parse(response.text)[1][1] == "Заявка, з комою"


def test_export_keeps_a_copy_in_export_dir(export_dir):
    client.post("/items", json={"title": "Шарф"})

    response = client.get("/reports/export.csv", params={"filename": "scarf.csv"})

    assert response.status_code == 200
    assert (export_dir / "scarf.csv").read_bytes().decode("utf-8") == response.text


@pytest.mark.parametrize(
    "filename",
    [
        "../escape.csv",
        "..\\escape.csv",
        "sub/inner.csv",
        "..",
        ".hidden.csv",
        "report.txt",
        "ok.csv\n",
        "a" * 101 + ".csv",
    ],
)
def test_export_rejects_filename_that_is_not_a_plain_csv_name(filename, tmp_path):
    response = client.get("/reports/export.csv", params={"filename": filename})

    assert response.status_code == 422
    assert list(tmp_path.rglob("*")) == []


def test_export_rejects_absolute_path(tmp_path):
    target = tmp_path / "absolute.csv"

    response = client.get("/reports/export.csv", params={"filename": str(target)})

    assert response.status_code == 422
    assert not target.exists()
