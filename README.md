# AccuKnox assignment: Problem Statement 1

Python 3.7+.

    pip install -r requirements.txt
    python mock_api.py                                         # terminal 1

    python task1_books.py                                      # live Open Library API
    python task1_books.py --url http://127.0.0.1:8000/books --db output/mock_books.db
    python task2_scores.py                                     # mock scores API
    python task3_csv_import.py sample_data/users.csv
    python -m pytest

| File | Purpose |
|---|---|
| `task1_books.py` | Books API to SQLite, then display |
| `task2_scores.py` | Scores API, averages, bar chart |
| `task3_csv_import.py` | CSV users to SQLite |
| `http_client.py` | Timeouts, retries, error handling |
| `mock_api.py` | Local API serving `sample_data/` |

The brief does not name an API. Task 1 defaults to Open Library's public search
API. Task 2 uses the local mock with invented scores; pass `--url` to use
another endpoint with the same JSON shape.
