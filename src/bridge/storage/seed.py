"""Synthetic fixtures for two nonprofits (SPEC 7)."""

from pathlib import Path

from . import database

ORGANIZATIONS = [("org_cb", "Community Bridge"), ("org_hh", "Harbor Help")]
STAFF = [
    ("cb_case", "org_cb", "Casey Worker", "case_worker"),
    ("cb_manager", "org_cb", "Morgan Manager", "program_manager"),
    ("cb_finance", "org_cb", "Frankie Finance", "finance"),
    ("hh_case", "org_hh", "Harper Worker", "case_worker"),
    ("hh_manager", "org_hh", "Hayden Manager", "program_manager"),
    ("hh_finance", "org_hh", "Harley Finance", "finance"),
]
PARTICIPANTS = [
    ("par_cb_1", "org_cb", "Sample Participant A"),
    ("par_cb_2", "org_cb", "Sample Participant B"),
    ("par_hh_1", "org_hh", "Sample Participant C"),
]
FUNDS = [
    ("fund_cb_general", "org_cb", "General Assistance", 1_000_000),
    ("fund_cb_transit", "org_cb", "Transportation", 50_000),
    ("fund_hh_general", "org_hh", "Housing Stability", 500_000),
]


def reset(path) -> None:
    """Delete the database and rebuild it with seed data. Stop servers first."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        Path(f"{path}{suffix}").unlink(missing_ok=True)

    db = database.connect(path, create=True)
    try:
        db.execute("PRAGMA journal_mode = WAL")
        db.executescript(Path(__file__).with_name("schema.sql").read_text())
        db.execute("BEGIN")
        db.executemany("INSERT INTO organizations VALUES (?, ?)", ORGANIZATIONS)
        db.executemany("INSERT INTO staff VALUES (?, ?, ?, ?)", STAFF)
        db.executemany("INSERT INTO participants VALUES (?, ?, ?)", PARTICIPANTS)
        db.executemany("INSERT INTO funds VALUES (?, ?, ?, ?)", FUNDS)
        db.execute("COMMIT")
    finally:
        db.close()
