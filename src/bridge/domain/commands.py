"""State changes (SPEC 3). Each runs inside one BEGIN IMMEDIATE transaction."""

import re
import uuid
from datetime import datetime, timezone

from ..errors import DomainError, invalid_input, invalid_state, not_found
from . import queries
from .contracts import KEY_PATTERN
from .money import parse_cents


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _text(value: str, field: str) -> str:
    value = value.strip()
    if not 1 <= len(value) <= 500:
        raise invalid_input(f"{field} must be 1 to 500 characters.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise invalid_input(f"{field} is not valid text.") from None
    return value


def _result(db, org_id: str, request_id: str, *, replayed: bool) -> dict:
    return {"request": queries.load_request(db, org_id, request_id), "replayed": replayed}


def create_request(db, staff, args: dict) -> dict:
    org_id = staff["org_id"]
    # The schema's "$" tolerates a trailing newline; fullmatch does not.
    if not re.fullmatch(KEY_PATTERN, args["idempotency_key"]):
        raise invalid_input("idempotency_key must be 8 to 128 letters, digits, '_' or '-'.")
    cents = parse_cents(args["amount"])
    purpose = _text(args["purpose"], "purpose")
    for table, field, label in (("participants", "participant_id", "Participant"),
                                ("funds", "fund_id", "Fund")):
        if not db.execute(f"SELECT 1 FROM {table} WHERE org_id = ? AND id = ?",
                          (org_id, args[field])).fetchone():
            raise not_found(label)

    existing = db.execute(
        "SELECT * FROM requests WHERE org_id = ? AND created_by = ? AND idempotency_key = ?",
        (org_id, staff["id"], args["idempotency_key"]),
    ).fetchone()
    if existing:
        same = (existing["participant_id"], existing["fund_id"], existing["amount_cents"],
                existing["purpose"]) == (args["participant_id"], args["fund_id"], cents, purpose)
        if not same:
            raise DomainError("IDEMPOTENCY_CONFLICT",
                              "This idempotency_key was used with different content.")
        return _result(db, org_id, existing["id"], replayed=True)

    request_id = f"req_{uuid.uuid4().hex}"
    db.execute(
        "INSERT INTO requests (id, org_id, participant_id, fund_id, purpose, amount_cents,"
        " status, idempotency_key, created_by, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)",
        (request_id, org_id, args["participant_id"], args["fund_id"], purpose, cents,
         args["idempotency_key"], staff["id"], _now()),
    )
    return _result(db, org_id, request_id, replayed=False)


def _request_row(db, org_id: str, request_id: str):
    row = db.execute("SELECT * FROM requests WHERE org_id = ? AND id = ?",
                     (org_id, request_id)).fetchone()
    if not row:
        raise not_found("Request")
    return row


def approve_request(db, staff, args: dict, before_write=None) -> dict:
    org_id = staff["org_id"]
    request = _request_row(db, org_id, args["request_id"])
    if request["status"] in ("approved", "paid"):
        return _result(db, org_id, request["id"], replayed=True)
    if request["status"] != "pending":
        raise invalid_state("Only a pending request can be approved.")

    fund = queries.fund_balances(db, org_id, request["fund_id"])[0]
    if request["amount_cents"] > fund["available_cents"]:
        raise DomainError("INSUFFICIENT_FUNDS", "The fund does not have enough available.")
    if before_write:  # test seam: pause between the funds check and the write
        before_write()
    db.execute(
        "UPDATE requests SET status = 'approved', decided_by = ?, decided_at = ?"
        " WHERE org_id = ? AND id = ?",
        (staff["id"], _now(), org_id, request["id"]),
    )
    return _result(db, org_id, request["id"], replayed=False)


def reject_request(db, staff, args: dict) -> dict:
    org_id = staff["org_id"]
    reason = _text(args["reason"], "reason") if "reason" in args else None
    request = _request_row(db, org_id, args["request_id"])
    if request["status"] == "rejected" and request["rejection_reason"] == reason:
        return _result(db, org_id, request["id"], replayed=True)
    if request["status"] != "pending":
        raise invalid_state("Only a pending request can be rejected.")
    db.execute(
        "UPDATE requests SET status = 'rejected', decided_by = ?, decided_at = ?,"
        " rejection_reason = ? WHERE org_id = ? AND id = ?",
        (staff["id"], _now(), reason, org_id, request["id"]),
    )
    return _result(db, org_id, request["id"], replayed=False)


def record_payment(db, staff, args: dict) -> dict:
    org_id = staff["org_id"]
    request = _request_row(db, org_id, args["request_id"])
    if request["status"] == "paid":
        return _result(db, org_id, request["id"], replayed=True)
    if request["status"] != "approved":
        raise invalid_state("Only an approved request can be paid.")
    db.execute(
        "INSERT INTO payments (id, org_id, request_id, amount_cents, recorded_by, recorded_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (f"pay_{uuid.uuid4().hex}", org_id, request["id"], request["amount_cents"],
         staff["id"], _now()),
    )
    db.execute("UPDATE requests SET status = 'paid' WHERE org_id = ? AND id = ?",
               (org_id, request["id"]))
    return _result(db, org_id, request["id"], replayed=False)
