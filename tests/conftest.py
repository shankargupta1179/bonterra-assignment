import sqlite3
from itertools import count

import pytest

from bridge.domain.service import Service
from bridge.errors import DomainError
from bridge.storage import seed

_keys = count(1)


def request_args(amount="300.00", fund="fund_cb_general", participant="par_cb_1", **extra):
    return {"participant_id": participant, "fund_id": fund, "purpose": "Rent", "amount": amount,
            "idempotency_key": f"test-key-{next(_keys):04d}", **extra}


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "bridge.db"
    seed.reset(path)
    return path


class World:
    """Services for each fixture identity plus helpers that inspect stored state."""

    def __init__(self, db_path):
        self.db_path = db_path

    def __getattr__(self, staff_id):
        return Service(self.db_path, staff_id)

    def create(self, amount="300.00", fund="fund_cb_general") -> str:
        return self.cb_case.call("create_request", request_args(amount, fund))["request"]["request_id"]

    def balance(self, fund="fund_cb_general") -> dict:
        return self.cb_case.call("get_funding_summary", {"fund_id": fund})["funds"][0]

    def snapshot(self) -> list:
        """Every business row, to prove a failed command changed nothing."""
        db = sqlite3.connect(self.db_path)
        try:
            return [db.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
                    for table in ("requests", "payments", "funds")]
        finally:
            db.close()

    def assert_rejected(self, code, staff_id, tool, args=None) -> str:
        before = self.snapshot()
        with pytest.raises(DomainError) as caught:
            Service(self.db_path, staff_id).call(tool, args or {})
        assert caught.value.code == code
        assert self.snapshot() == before
        return caught.value.message


@pytest.fixture
def world(db_path):
    return World(db_path)
