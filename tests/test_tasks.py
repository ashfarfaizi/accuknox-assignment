import sqlite3
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
import mock_api
import task1_books as t1
import task2_scores as t2
import task3_csv_import as t3
from http_client import APIError, get_json


@pytest.fixture
def conn():
    connection = sqlite3.connect(":memory:")
    yield connection
    connection.close()


@pytest.fixture
def api():
    server = ThreadingHTTPServer(("127.0.0.1", 0), mock_api.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_books_end_to_end_without_duplicates(api, conn):
    books = t1.parse_books(get_json(api + "/books"))
    t1.save_books(conn, books)
    t1.save_books(conn, books)
    assert len(t1.load_books(conn)) == 5


def test_parses_open_library_format():
    payload = {"docs": [
        {"title": "A", "author_name": ["X", "Y"], "first_publish_year": 1999},
        {"title": "B"}, {"author_name": ["no title"]}]}
    assert t1.parse_books(payload) == [("A", "X, Y", 1999),
                                       ("B", "Unknown", None)]


def test_sql_injection_text_is_stored_as_data(conn):
    evil = "x'); DROP TABLE books;--"
    t1.save_books(conn, [(evil, "A", 2000)])
    assert t1.load_books(conn) == [(evil, "A", 2000)]


def test_http_error_is_reported(api):
    with pytest.raises(APIError):
        get_json(api + "/missing")


def test_scores_reject_bad_rows_and_average():
    rows, rejected = t2.clean_scores([
        {"student": "A", "score": 80}, {"student": "A", "score": "90"},
        {"student": "B", "score": 40}, {"student": "B", "score": None},
        {"student": "B", "score": 101}, {"student": "B", "score": "nan"}])
    per_student, overall = t2.averages(rows)
    assert rejected == 3
    assert per_student == {"A": 85, "B": 40}
    assert overall == 70


def test_no_scores_is_an_error():
    with pytest.raises(ValueError):
        t2.averages([])


def test_chart_is_written(tmp_path):
    path = tmp_path / "chart.png"
    t2.draw_chart({"A": 85, "B": 40}, 70, path)
    assert path.read_bytes().startswith(b"\x89PNG")


def test_csv_import_validates_and_is_repeatable(conn):
    path = ROOT / "sample_data" / "users.csv"
    inserted, skipped = t3.import_users(conn, path)
    assert inserted == 4
    assert [reason for _, reason in skipped] == [
        "invalid email", "missing name", "duplicate email"]
    assert t3.import_users(conn, path)[0] == 0


def test_csv_missing_column(tmp_path, conn):
    path = tmp_path / "bad.csv"
    path.write_text("name,phone\nA,1\n")
    with pytest.raises(ValueError, match="email"):
        t3.import_users(conn, path)
