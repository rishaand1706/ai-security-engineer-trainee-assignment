"""Unit and integration tests for the three tasks. Run: python -m pytest -q"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import task1_books_api_to_sqlite as t1  # noqa: E402
import task2_scores_api_chart as t2  # noqa: E402
import task3_csv_to_sqlite as t3  # noqa: E402
from mock_scores_api import start_server  # noqa: E402


# ---- Task 1 -----------------------------------------------------------------
def test_parse_book_maps_fields_and_skips_incomplete():
    b = t1.parse_book({"key": "/works/OL1W", "title": " Dune ", "author_name": ["Frank Herbert"],
                       "first_publish_year": 1965})
    assert b == t1.Book("/works/OL1W", "Dune", "Frank Herbert", 1965)
    assert t1.parse_book({"key": "/works/OL2W"}) is None            # no title
    many = t1.parse_book({"key": "k", "title": "T", "author_name": ["A", "B", "C"]})
    assert many.author == "A, B et al." and many.publication_year is None


def test_save_books_upserts_instead_of_duplicating():
    conn = t1.connect(":memory:")
    t1.save_books(conn, [t1.Book("k1", "Old title", "A", 2001)])
    t1.save_books(conn, [t1.Book("k1", "New title", "A", 2001), t1.Book("k2", "Other", None, None)])
    rows = conn.execute("SELECT source_key, title FROM books ORDER BY source_key").fetchall()
    assert rows == [("k1", "New title"), ("k2", "Other")]


# ---- Task 2 -----------------------------------------------------------------
def test_summarize_computes_student_subject_and_class_averages():
    s = t2.summarize(t2.parse_students([
        {"name": "A", "scores": {"Math": 90, "English": 70}},
        {"name": "B", "scores": {"Math": 60, "English": 80}},
    ]))
    assert [st.name for st in s.students] == ["A", "B"]          # 80 vs 70, highest first
    assert s.subject_averages == {"English": 75.0, "Math": 75.0}
    assert s.class_average == 75.0


def test_parse_students_rejects_out_of_range_scores():
    with pytest.raises(ValueError, match="not in 0-100"):
        t2.parse_students([{"name": "A", "scores": {"Math": 120}}])


def test_fetch_from_local_api_and_plot(tmp_path):
    server, url = start_server()
    try:
        raw = t2.fetch_students(url)
    finally:
        server.shutdown()
    summary = t2.summarize(t2.parse_students(raw))
    assert len(summary.students) == 12
    out = t2.plot_averages(summary, tmp_path / "chart.png")
    assert out.stat().st_size > 10_000


# ---- Task 3 -----------------------------------------------------------------
def _csv(tmp_path, text):
    p = tmp_path / "users.csv"
    p.write_text(text, encoding="utf-8")
    return p


def test_import_counts_inserted_duplicates_and_rejects(tmp_path):
    p = _csv(tmp_path, "name,email\nA One,a@x.com\n B  Two ,B@X.com\nA Dup,A@X.COM\n,c@x.com\nD,bad-email\n")
    conn = t3.connect(":memory:")
    rep = t3.import_csv(p, conn)
    assert (rep.rows_read, rep.inserted, rep.duplicates) == (5, 2, 1)
    assert [r[1] for r in rep.rejected] == ["missing name", "invalid email"]
    assert conn.execute("SELECT name, email FROM users WHERE id = 2").fetchone() == ("B Two", "b@x.com")
    again = t3.import_csv(p, conn)                                  # rerun is idempotent
    assert (again.inserted, again.duplicates) == (0, 3)


def test_import_rejects_file_without_email_column(tmp_path):
    with pytest.raises(ValueError, match="missing column"):
        t3.import_csv(_csv(tmp_path, "name,phone\nA,123\n"), t3.connect(":memory:"))
