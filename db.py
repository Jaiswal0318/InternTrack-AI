"""
db.py — Database helpers for InternTrack AI
Manages a local SQLite database (interntrack.db) with a single table: entries.
"""

import sqlite3

DB_PATH = "interntrack.db"


def init_db():
    """Create the database file and the entries table if they don't exist."""
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS entries (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                date  TEXT    NOT NULL,
                task  TEXT    NOT NULL,
                hours REAL    NOT NULL,
                notes TEXT
            )
            """
        )
        conn.commit()
    except sqlite3.Error as e:
        print(f"[db] Error initialising database: {e}")
    finally:
        if conn:
            conn.close()


def add_entry(date: str, task: str, hours: float, notes: str = "") -> bool:
    """
    Insert a new work entry.

    Args:
        date:  ISO date string, e.g. "2026-12-08"
        task:  Short description of the work done
        hours: Time spent (supports decimals, e.g. 1.5)
        notes: Optional extra detail

    Returns:
        True on success, False on error.
    """
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            "INSERT INTO entries (date, task, hours, notes) VALUES (?, ?, ?, ?)",
            (date, task, hours, notes),
        )
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"[db] Error adding entry: {e}")
        return False
    finally:
        if conn:
            conn.close()


def get_all_entries() -> list:
    """Return all entries ordered by date descending (newest first)."""
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM entries ORDER BY date DESC"
        ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        print(f"[db] Error fetching entries: {e}")
        return []
    finally:
        if conn:
            conn.close()


def get_entries_between(start_date: str, end_date: str) -> list:
    """
    Return entries where date falls between start_date and end_date (inclusive).

    Args:
        start_date: ISO date string, e.g. "2026-12-02"
        end_date:   ISO date string, e.g. "2026-12-08"

    Returns:
        List of dicts, one per matching entry, ordered by date ascending.
    """
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM entries WHERE date BETWEEN ? AND ? ORDER BY date ASC",
            (start_date, end_date),
        ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        print(f"[db] Error fetching entries between {start_date} and {end_date}: {e}")
        return []
    finally:
        if conn:
            conn.close()


def delete_entry(entry_id: int) -> bool:
    """
    Delete the entry with the given id.

    Args:
        entry_id: The integer primary key of the row to delete.

    Returns:
        True if exactly one row was deleted, False otherwise.
    """
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        conn.commit()
        return cursor.rowcount == 1
    except sqlite3.Error as e:
        print(f"[db] Error deleting entry {entry_id}: {e}")
        return False
    finally:
        if conn:
            conn.close()
