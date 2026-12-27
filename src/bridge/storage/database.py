"""Connections and transactions (SPEC 3.4)."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

BUSY_TIMEOUT_SECONDS = 5.0


def connect(path, *, create: bool = False) -> sqlite3.Connection:
    mode = "rwc" if create else "rw"  # "rw" never creates a missing database
    db = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode={mode}", uri=True,
                         timeout=BUSY_TIMEOUT_SECONDS, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


@contextmanager
def transaction(path, *, write: bool):
    """Writers take the write lock up front, so check-then-update cannot interleave."""
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield db
        except BaseException:
            db.execute("ROLLBACK")
            raise
        db.execute("COMMIT")
    finally:
        db.close()


def is_busy(error: sqlite3.OperationalError) -> bool:
    return getattr(error, "sqlite_errorname", "").startswith(("SQLITE_BUSY", "SQLITE_LOCKED"))


def find_staff(db, staff_id: str | None):
    return db.execute("SELECT id, org_id, role FROM staff WHERE id = ?", (staff_id,)).fetchone()
