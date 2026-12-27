"""State transitions and funding calculations."""

from conftest import request_args


def test_ac01_approval_reserves_and_payment_moves_to_paid(world):
    request_id = world.create("300.00")
    assert world.balance()["available"] == "10000.00"

    world.cb_manager.call("approve_request", {"request_id": request_id})
    balance = world.balance()
    assert (balance["committed"], balance["paid"], balance["available"]) == ("300.00", "0.00", "9700.00")

    result = world.cb_finance.call("record_payment", {"request_id": request_id})
    assert result["request"]["status"] == "paid"
    assert result["request"]["payment"]["amount"] == "300.00"
    balance = world.balance()
    assert (balance["committed"], balance["paid"], balance["available"]) == ("0.00", "300.00", "9700.00")


def test_ac02_rejection_leaves_funding_unchanged(world):
    request_id = world.create()
    before = world.balance()
    result = world.cb_manager.call("reject_request", {"request_id": request_id, "reason": " no "})
    assert result["request"]["status"] == "rejected"
    assert result["request"]["rejection_reason"] == "no"
    assert world.balance() == before


def test_ac03_insufficient_funds(world):
    first = world.create("300.00", "fund_cb_transit")
    second = world.create("300.00", "fund_cb_transit")
    world.cb_manager.call("approve_request", {"request_id": first})
    world.assert_rejected("INSUFFICIENT_FUNDS", "cb_manager", "approve_request", {"request_id": second})
    assert world.cb_case.call("get_request", {"request_id": second})["request"]["status"] == "pending"
    assert world.balance("fund_cb_transit")["available"] == "200.00"


def test_ac04_exact_remaining_amount_is_allowed(world):
    request_id = world.create("500.00", "fund_cb_transit")
    world.cb_manager.call("approve_request", {"request_id": request_id})
    assert world.balance("fund_cb_transit")["available"] == "0.00"


def test_ac12_cents_add_exactly(world):
    for amount in ("0.10", "0.20"):
        world.cb_manager.call("approve_request", {"request_id": world.create(amount)})
    assert world.balance()["committed"] == "0.30"


def test_list_requests_filters_and_totals(world):
    first = world.create("300.00")
    world.create("20.00", "fund_cb_transit")
    world.cb_manager.call("approve_request", {"request_id": first})
    listed = world.cb_finance.call("list_requests", {"status": "approved"})["requests"]
    assert [r["request_id"] for r in listed] == [first]
    totals = world.cb_finance.call("get_funding_summary")["totals"]
    assert totals == {"allocation": "10500.00", "committed": "300.00", "paid": "0.00",
                      "available": "10200.00"}


def test_create_reports_not_replayed(world):
    assert world.cb_case.call("create_request", request_args())["replayed"] is False
