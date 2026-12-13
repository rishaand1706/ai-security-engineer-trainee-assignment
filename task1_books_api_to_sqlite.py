"""Task 1: fetch books from a REST API, store them in SQLite, and display them.

Source: Open Library's public search API (no key needed). Each JSON record
carries a title, author names and the first publication year.

    python task1_books_api_to_sqlite.py --query "artificial intelligence" --limit 15
"""
from __future__ import annotations

import argparse
import logging
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API_URL = "https://openlibrary.org/search.json"
FIELDS = "key,title,author_name,first_publish_year"
DEFAULT_DB = Path(__file__).parent / "output" / "books.db"

log = logging.getLogger("books")

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id               INTEGER PRIMARY KEY,
    source_key       TEXT    NOT NULL UNIQUE,  -- the API's own id: a rerun updates, never duplicates
    title            TEXT    NOT NULL,
    author           TEXT,
    publication_year INTEGER CHECK (publication_year BETWEEN 0 AND 2100),
    fetched_at       TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_books_year ON books (publication_year);
"""


@dataclass(frozen=True)
class Book:
    source_key: str
    title: str
    author: str | None
    publication_year: int | None


def make_session(retries: int = 3) -> requests.Session:
    """HTTP session that retries rate limits and server errors with exponential backoff."""
    retry = Retry(total=retries, backoff_factor=0.5,
                  status_forcelist=(429, 500, 502, 503, 504), allowed_methods=("GET",))
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "books-to-sqlite-demo/1.0"
    return session


def fetch_books(session: requests.Session, query: str, limit: int, timeout: float = 15.0) -> list[dict]:
    """GET the search endpoint and return the raw records. Fails loudly on a bad response."""
    resp = session.get(API_URL, params={"q": query, "fields": FIELDS, "limit": limit}, timeout=timeout)
    resp.raise_for_status()
    docs = resp.json().get("docs")
    if not isinstance(docs, list):
        raise ValueError("Unexpected API response: no 'docs' list")
    return docs


def _join_authors(names: list[str]) -> str | None:
    if not names:
        return None
    return ", ".join(names[:2]) + (" et al." if len(names) > 2 else "")


def parse_book(raw: dict) -> Book | None:
    """Map one API record to a Book. Returns None when the id or title is missing."""
    key, title = raw.get("key"), (raw.get("title") or "").strip()
    if not key or not title:
        return None
    year = raw.get("first_publish_year")
    return Book(source_key=key, title=title,
                author=_join_authors(raw.get("author_name") or []),
                publication_year=year if isinstance(year, int) else None)


def connect(db_path: Path | str) -> sqlite3.Connection:
    if str(db_path) != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    return conn


def save_books(conn: sqlite3.Connection, books: list[Book]) -> None:
    """Upsert in one transaction: every row lands or none does."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with conn:
        conn.executemany(
            """
            INSERT INTO books (source_key, title, author, publication_year, fetched_at)
            VALUES (:source_key, :title, :author, :publication_year, :fetched_at)
            ON CONFLICT (source_key) DO UPDATE SET
                title = excluded.title,
                author = excluded.author,
                publication_year = excluded.publication_year,
                fetched_at = excluded.fetched_at
            """,
            [{**asdict(b), "fetched_at": now} for b in books],
        )


def display_books(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT title, author, publication_year FROM books "
        "ORDER BY publication_year IS NULL, publication_year, title"
    ).fetchall()
    cut = lambda s, n: (s or "-") if len(s or "-") <= n else s[: n - 1] + "…"
    print(f"\n{'Year':>4}  {'Title':<46}  Author")
    print(f"{'-' * 4}  {'-' * 46}  {'-' * 30}")
    for title, author, year in rows:
        print(f"{year or '-':>4}  {cut(title, 46):<46}  {cut(author, 30)}")
    print(f"\n{len(rows)} books in the database")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--query", default="artificial intelligence", help="search terms")
    parser.add_argument("--limit", type=int, default=15, help="records to fetch (1-100)")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite file")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    raw = fetch_books(make_session(), args.query, max(1, min(args.limit, 100)))
    books = [b for b in map(parse_book, raw) if b]
    log.info("fetched %d records, %d valid, %d skipped", len(raw), len(books), len(raw) - len(books))

    with connect(args.db) as conn:
        save_books(conn, books)
        display_books(conn)
    conn.close()


if __name__ == "__main__":
    main()
