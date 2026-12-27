import pytest

from bridge.errors import DomainError
from conftest import request_args


def test_ac05_repeated_approval_and_payment_have_one_effect(world):
    request_id = {"request_id": world.create()}
    first = world.cb_manager.call("approve_request", request_id)
    again = world.cb_manager.call("approve_request", request_id)
    assert (first["replayed"], again["replayed"]) == (False, True)
    assert again["request"] == first["request"]

    paid = world.cb_finance.call("record_payment", request_id)
    state = world.snapshot()
    repaid = world.cb_finance.call("record_payment", request_id)
    reapproved = world.cb_manager.call("approve_request", request_id)

    assert repaid["replayed"] and reapproved["replayed"]
    assert repaid["request"] == paid["request"]
    assert world.snapshot() == state
    assert len(state[1]) == 1  # one payment row
    assert world.balance()["paid"] == "300.00"


def test_ac06_create_retry_and_conflict(world):
    args = request_args("300")
    first = world.cb_case.call("create_request", args)
    again = world.cb_case.call("create_request", {**args, "amount": "300.00", "purpose": " Rent "})
    assert again["replayed"] is True
    assert again["request"]["request_id"] == first["request"]["request_id"]
    world.assert_rejected("IDEMPOTENCY_CONFLICT", "cb_case", "create_request",
                          {**args, "amount": "301.00"})
    assert len(world.snapshot()[0]) == 1


def test_failed_create_does_not_consume_the_key(world):
    args = request_args()
    with pytest.raises(DomainError):
        world.cb_case.call("create_request", {**args, "fund_id": "missing"})
    assert world.cb_case.call("create_request", args)["replayed"] is False


def test_rejection_replay_requires_the_same_reason(world):
    args = {"request_id": world.create(), "reason": "Duplicate"}
    world.cb_manager.call("reject_request", args)
    assert world.cb_manager.call("reject_request", args)["replayed"] is True
    world.assert_rejected("INVALID_STATE", "cb_manager", "reject_request", {**args, "reason": "Other"})


def test_ac07_disallowed_transitions(world):
    pending, rejected, approved = world.create(), world.create(), world.create()
    world.cb_manager.call("reject_request", {"request_id": rejected})
    world.cb_manager.call("approve_request", {"request_id": approved})
    for staff, tool, request_id in [
        ("cb_finance", "record_payment", pending),
        ("cb_finance", "record_payment", rejected),
        ("cb_manager", "approve_request", rejected),
        ("cb_manager", "reject_request", approved),
    ]:
        world.assert_rejected("INVALID_STATE", staff, tool, {"request_id": request_id})
