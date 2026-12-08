"""
test_db.py — pytest tests for db.py

Run with:  pytest test_db.py -v

Uses a temporary in-memory (or temp-file) database so tests never touch
the real interntrack.db.
"""

import os
import tempfile

import pytest

import db


# ── Fixture: redirect DB_PATH to a fresh temp file per test ──────────────────

@pytest.fixture(autouse=True)
def temp_db(monkeypatch, tmp_path):
    """Point db.DB_PATH at a fresh temp file for every test."""
    test_db_path = str(tmp_path / "test.db")
    monkeypatch.setattr(db, "DB_PATH", test_db_path)
    db.init_db()
    return test_db_path


# ── init_db ───────────────────────────────────────────────────────────────────

class TestInitDb:
    def test_creates_entries_table(self, temp_db):
        """init_db should create the entries table without errors."""
        import sqlite3
        conn = sqlite3.connect(temp_db)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='entries'"
        ).fetchall()
        conn.close()
        assert len(tables) == 1

    def test_idempotent(self):
        """Calling init_db twice should not raise an error."""
        db.init_db()   # second call — table already exists


# ── add_entry ─────────────────────────────────────────────────────────────────

class TestAddEntry:
    def test_returns_true_on_success(self):
        ok = db.add_entry("2026-12-02", "Wrote tests", 2.5, "auth module")
        assert ok is True

    def test_entry_persists(self):
        db.add_entry("2026-12-02", "Wrote tests", 2.5, "auth module")
        entries = db.get_all_entries()
        assert len(entries) == 1
        assert entries[0]["task"] == "Wrote tests"
        assert entries[0]["hours"] == 2.5
        assert entries[0]["notes"] == "auth module"
        assert entries[0]["date"] == "2026-12-02"

    def test_notes_optional(self):
        ok = db.add_entry("2026-12-03", "Code review", 1.0)
        assert ok is True
        entries = db.get_all_entries()
        assert entries[0]["notes"] == ""

    def test_hours_stored_as_float(self):
        db.add_entry("2026-12-02", "Half hour task", 0.5)
        entries = db.get_all_entries()
        assert isinstance(entries[0]["hours"], float)

    def test_returns_false_on_bad_db_path(self, monkeypatch):
        monkeypatch.setattr(db, "DB_PATH", "/no/such/path/db.sqlite")
        ok = db.add_entry("2026-12-02", "task", 1.0)
        assert ok is False


# ── get_all_entries ───────────────────────────────────────────────────────────

class TestGetAllEntries:
    def test_empty_table_returns_empty_list(self):
        assert db.get_all_entries() == []

    def test_returns_all_rows(self):
        db.add_entry("2026-12-02", "Task A", 1.0)
        db.add_entry("2026-12-03", "Task B", 2.0)
        entries = db.get_all_entries()
        assert len(entries) == 2

    def test_ordered_newest_first(self):
        db.add_entry("2026-12-02", "Monday", 1.0)
        db.add_entry("2026-12-05", "Thursday", 2.0)
        db.add_entry("2026-12-03", "Tuesday", 1.5)
        entries = db.get_all_entries()
        dates = [e["date"] for e in entries]
        assert dates == sorted(dates, reverse=True)

    def test_rows_are_dicts(self):
        db.add_entry("2026-12-02", "Task A", 1.0)
        entries = db.get_all_entries()
        assert isinstance(entries[0], dict)
        assert "task" in entries[0]

    def test_returns_empty_list_on_bad_db_path(self, monkeypatch):
        monkeypatch.setattr(db, "DB_PATH", "/no/such/path/db.sqlite")
        assert db.get_all_entries() == []


# ── get_entries_between ───────────────────────────────────────────────────────

class TestGetEntriesBetween:
    def test_returns_entries_in_range(self):
        db.add_entry("2026-12-01", "Before range", 1.0)
        db.add_entry("2026-12-02", "Start of range", 1.0)
        db.add_entry("2026-12-04", "Middle", 2.0)
        db.add_entry("2026-12-06", "End of range", 1.5)
        db.add_entry("2026-12-07", "After range", 1.0)

        entries = db.get_entries_between("2026-12-02", "2026-12-06")
        tasks = [e["task"] for e in entries]

        assert "Before range" not in tasks
        assert "After range" not in tasks
        assert "Start of range" in tasks
        assert "Middle" in tasks
        assert "End of range" in tasks

    def test_inclusive_boundaries(self):
        db.add_entry("2026-12-02", "On start boundary", 1.0)
        db.add_entry("2026-12-06", "On end boundary", 1.0)
        entries = db.get_entries_between("2026-12-02", "2026-12-06")
        assert len(entries) == 2

    def test_no_matches_returns_empty_list(self):
        db.add_entry("2026-12-01", "Outside range", 1.0)
        entries = db.get_entries_between("2026-12-10", "2026-12-15")
        assert entries == []

    def test_ordered_oldest_first(self):
        db.add_entry("2026-12-05", "Thursday", 2.0)
        db.add_entry("2026-12-02", "Monday", 1.0)
        db.add_entry("2026-12-03", "Tuesday", 1.5)
        entries = db.get_entries_between("2026-12-01", "2026-12-07")
        dates = [e["date"] for e in entries]
        assert dates == sorted(dates)

    def test_returns_empty_list_on_bad_db_path(self, monkeypatch):
        monkeypatch.setattr(db, "DB_PATH", "/no/such/path/db.sqlite")
        assert db.get_entries_between("2026-12-01", "2026-12-07") == []


# ── delete_entry ──────────────────────────────────────────────────────────────

class TestDeleteEntry:
    def test_returns_true_when_row_exists(self):
        db.add_entry("2026-12-02", "Task A", 1.0)
        entry_id = db.get_all_entries()[0]["id"]
        assert db.delete_entry(entry_id) is True

    def test_row_is_gone_after_delete(self):
        db.add_entry("2026-12-02", "Task A", 1.0)
        entry_id = db.get_all_entries()[0]["id"]
        db.delete_entry(entry_id)
        assert db.get_all_entries() == []

    def test_returns_false_for_nonexistent_id(self):
        # No rows in DB — id 999 does not exist
        assert db.delete_entry(999) is False

    def test_only_target_row_deleted(self):
        db.add_entry("2026-12-02", "Keep me",   1.0)
        db.add_entry("2026-12-03", "Delete me", 2.0)
        all_entries = db.get_all_entries()
        delete_id = next(e["id"] for e in all_entries if e["task"] == "Delete me")
        db.delete_entry(delete_id)
        remaining = db.get_all_entries()
        assert len(remaining) == 1
        assert remaining[0]["task"] == "Keep me"

    def test_returns_false_on_bad_db_path(self, monkeypatch):
        monkeypatch.setattr(db, "DB_PATH", "/no/such/path/db.sqlite")
        assert db.delete_entry(1) is False
