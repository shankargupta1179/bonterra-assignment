import pytest

from conftest import request_args


@pytest.mark.parametrize("override", [
    {"amount": "0"}, {"amount": "-1"}, {"amount": "1.005"}, {"amount": "1e3"}, {"amount": "1,000"},
    {"amount": "300\n"}, {"amount": 300}, {"amount": 300.0}, {"amount": None},
    {"purpose": "   "}, {"purpose": "x" * 501}, {"purpose": "\ud800"},
    {"idempotency_key": "short"}, {"idempotency_key": "has-newline\n"},
    {"participant_id": ""}, {"role": "program_manager"}, {"org_id": "org_hh"},
])
def test_ac11_invalid_create_input(world, override):
    world.assert_rejected("INVALID_INPUT", "cb_case", "create_request", {**request_args(), **override})


@pytest.mark.parametrize("tool,args", [
    ("approve_request", {}), ("list_requests", {"status": "open"}),
    ("reject_request", {"request_id": "x", "reason": " "}), ("delete_everything", {}),
])
def test_ac11_invalid_other_input(world, tool, args):
    world.assert_rejected("INVALID_INPUT", "cb_manager", tool, args)


def test_database_refuses_cross_nonprofit_rows(world):
    import sqlite3

    from bridge.storage import database

    db = database.connect(world.db_path)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO requests (id, org_id, participant_id, fund_id, purpose, amount_cents, status,"
            " idempotency_key, created_by, created_at) VALUES"
            " ('r', 'org_cb', 'par_hh_1', 'fund_cb_general', 'p', 1, 'pending', 'k', 'cb_case', 't')")
    db.close()


def test_reset_is_repeatable(world):
    from bridge.storage import seed

    fresh = world.snapshot()
    world.create()
    seed.reset(world.db_path)
    assert world.snapshot() == fresh
