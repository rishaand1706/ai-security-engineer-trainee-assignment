"""Task 3: import users from a CSV file (name, email) into SQLite.

Rows are cleaned and validated first; bad rows go to a rejects file with the
reason, duplicates (in the file or already in the table) are skipped, and the
whole import is one transaction.

    python task3_csv_to_sqlite.py data/users.csv
"""
from __future__ import annotations

import argparse
import csv
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

OUT = Path(__file__).parent / "output"
REQUIRED = ("name", "email")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL CHECK (length(name) > 0),
    email      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


@dataclass
class ImportReport:
    rows_read: int = 0
    inserted: int = 0
    duplicates: int = 0
    rejected: list[tuple[int, str, dict]] = field(default_factory=list)  # (line, reason, row)


def clean_row(row: dict) -> tuple[dict | None, str | None]:
    """Normalise one row. Returns (clean_row, None) or (None, reason)."""
    name = " ".join((row.get("name") or "").split())   # trims and collapses inner spaces
    email = (row.get("email") or "").strip().lower()
    if not name:
        return None, "missing name"
    if not email:
        return None, "missing email"
    if not EMAIL_RE.match(email):
        return None, "invalid email"
    return {"name": name, "email": email}, None


def connect(db_path: Path | str) -> sqlite3.Connection:
    if str(db_path) != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    return conn


def import_csv(csv_path: Path, conn: sqlite3.Connection, batch_size: int = 500) -> ImportReport:
    rep = ImportReport()
    batch: list[dict] = []

    def flush() -> None:
        before = conn.total_changes
        conn.executemany("INSERT INTO users (name, email) VALUES (:name, :email) "
                         "ON CONFLICT (email) DO NOTHING", batch)
        added = conn.total_changes - before
        rep.inserted += added
        rep.duplicates += len(batch) - added
        batch.clear()

    # utf-8-sig drops the byte-order mark Excel adds to exported CSVs
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = {(h or "").strip().lower() for h in reader.fieldnames or []}
        if missing := [c for c in REQUIRED if c not in headers]:
            raise ValueError(f"{csv_path}: missing column(s) {', '.join(missing)}")
        with conn:  # one transaction: a crash midway leaves the table untouched
            for line_no, raw in enumerate(reader, start=2):  # line 1 is the header
                rep.rows_read += 1
                row = {(k or "").strip().lower(): v for k, v in raw.items()}
                clean, reason = clean_row(row)
                if reason:
                    rep.rejected.append((line_no, reason, row))
                    continue
                batch.append(clean)
                if len(batch) >= batch_size:   # stream large files in fixed-size batches
                    flush()
            if batch:
                flush()
    return rep


def write_rejects(rep: ImportReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["line", "reason", "name", "email"])
        for line, reason, raw in rep.rejected:
            w.writerow([line, reason, raw.get("name"), raw.get("email")])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv", type=Path, help="CSV with at least name and email columns")
    parser.add_argument("--db", type=Path, default=OUT / "users.db")
    parser.add_argument("--rejects", type=Path, default=OUT / "rejected_rows.csv")
    args = parser.parse_args()

    conn = connect(args.db)
    rep = import_csv(args.csv, conn)
    write_rejects(rep, args.rejects)

    print(f"rows read {rep.rows_read} | inserted {rep.inserted} | "
          f"duplicates skipped {rep.duplicates} | rejected {len(rep.rejected)}")
    for line, reason, raw in rep.rejected:
        print(f"  line {line}: {reason} -> {raw.get('name')!r}, {raw.get('email')!r}")
    print(f"\nusers table ({conn.execute('SELECT count(*) FROM users').fetchone()[0]} rows):")
    for uid, name, email in conn.execute("SELECT id, name, email FROM users ORDER BY id"):
        print(f"  {uid:>3}  {name:<16} {email}")
    conn.close()


if __name__ == "__main__":
    main()
