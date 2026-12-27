"""Task 1: fetch books from a REST API, store them in SQLite, display them.

    python task1_books.py --query "computer security" --limit 10
    python task1_books.py --url http://127.0.0.1:8000/books     # offline mock
"""
import argparse
import sqlite3
import sys
from contextlib import closing

from http_client import APIError, get_json

DEFAULT_URL = "https://openlibrary.org/search.json"

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id               INTEGER PRIMARY KEY,
    title            TEXT NOT NULL,
    author           TEXT NOT NULL,
    publication_year INTEGER,
    UNIQUE (title, author)
)
"""


def parse_books(payload):
    """Accept Open Library's {"docs": [...]} or a plain list of books."""
    records = payload.get("docs") if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise APIError("Unexpected response: no list of books found")
    books = []
    for record in records:
        if not isinstance(record, dict):
            continue
        title = str(record.get("title") or "").strip()
        if not title:
            continue  # a book without a title is not useful
        author = record.get("author") or record.get("author_name") or "Unknown"
        if isinstance(author, list):
            author = ", ".join(map(str, author))
        year = record.get("publication_year", record.get("first_publish_year"))
        try:
            year = int(year)
        except (TypeError, ValueError):
            year = None
        books.append((title, str(author).strip(), year))
    return books


def save_books(conn, books):
    """Upsert, so running the script twice does not create duplicates."""
    with conn:  # one transaction: all rows are saved, or none
        conn.execute(SCHEMA)
        conn.executemany(
            """INSERT INTO books (title, author, publication_year)
               VALUES (?, ?, ?)
               ON CONFLICT (title, author) DO UPDATE SET
                   publication_year = COALESCE(excluded.publication_year,
                                               publication_year)""",
            books)


def load_books(conn):
    return conn.execute("""SELECT title, author, publication_year FROM books
                           ORDER BY publication_year IS NULL,
                                    publication_year, title""").fetchall()


def display(books):
    print(f"{'TITLE':<44} {'AUTHOR':<30} YEAR")
    print("-" * 80)
    for title, author, year in books:
        print(f"{title[:43]:<44} {author[:29]:<30} {year or '-'}")
    print(f"\n{len(books)} book(s) in database")


def main():
    parser = argparse.ArgumentParser(description="Books API to SQLite")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--query", default="computer security")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--db", default="output/books.db")
    args = parser.parse_args()
    params = {"q": args.query, "limit": args.limit,
              "fields": "title,author_name,first_publish_year"}
    try:
        books = parse_books(get_json(args.url, params))
        with closing(sqlite3.connect(args.db)) as conn:
            save_books(conn, books)
            display(load_books(conn))
    except (APIError, sqlite3.Error) as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
