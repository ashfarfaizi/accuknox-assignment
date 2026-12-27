"""Task 3: import users (name, email) from a CSV file into SQLite.

    python task3_csv_import.py sample_data/users.csv
"""
import argparse
import csv
import re
import sqlite3
import sys
from contextlib import closing

# A practical shape check. Only a confirmation email proves an address works.
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
)
"""


def read_users(path):
    """Yield (line number, name, email, problem); problem is None if valid."""
    # utf-8-sig also handles the byte-order mark that Excel adds
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        reader.fieldnames = [(field or "").strip().lower()
                             for field in reader.fieldnames or []]
        missing = {"name", "email"} - set(reader.fieldnames)
        if missing:
            raise ValueError(f"Missing column(s): {', '.join(sorted(missing))}")
        for row in reader:
            name = (row["name"] or "").strip()
            email = (row["email"] or "").strip().lower()
            problem = None
            if not name:
                problem = "missing name"
            elif not EMAIL.fullmatch(email):
                problem = "invalid email"
            yield reader.line_num, name, email, problem


def import_users(conn, path):
    """Import valid rows in one transaction. Return (inserted, skipped)."""
    inserted, skipped = 0, []
    with conn:
        conn.execute(SCHEMA)
        for line, name, email, problem in read_users(path):
            if not problem:
                cursor = conn.execute(
                    """INSERT INTO users (name, email) VALUES (?, ?)
                       ON CONFLICT (email) DO NOTHING""", (name, email))
                if cursor.rowcount:
                    inserted += 1
                    continue
                problem = "duplicate email"
            skipped.append((line, problem))
    return inserted, skipped


def main():
    parser = argparse.ArgumentParser(description="CSV users to SQLite")
    parser.add_argument("csv_file")
    parser.add_argument("--db", default="output/users.db")
    args = parser.parse_args()
    try:
        with closing(sqlite3.connect(args.db)) as conn:
            inserted, skipped = import_users(conn, args.csv_file)
            total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        sys.exit(f"Error: {exc}")
    print(f"Inserted {inserted}, skipped {len(skipped)}, total in DB {total}")
    for line, problem in skipped:  # line numbers only: no personal data in logs
        print(f"  line {line}: {problem}")


if __name__ == "__main__":
    main()
