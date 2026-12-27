"""Read models. Every query is scoped by org_id (SPEC 6)."""

from ..errors import not_found
from .money import format_cents

_REQUEST_SQL = """
SELECT r.*, p.id AS payment_id, p.amount_cents AS payment_cents,
       p.recorded_by, p.recorded_at
FROM requests r
LEFT JOIN payments p ON p.org_id = r.org_id AND p.request_id = r.id
WHERE r.org_id = ?
"""


def _to_request(row) -> dict:
    payment = None
    if row["payment_id"]:
        payment = {"payment_id": row["payment_id"], "amount": format_cents(row["payment_cents"]),
                   "recorded_by": row["recorded_by"], "recorded_at": row["recorded_at"]}
    return {
        "request_id": row["id"], "participant_id": row["participant_id"],
        "fund_id": row["fund_id"], "purpose": row["purpose"],
        "amount": format_cents(row["amount_cents"]), "status": row["status"],
        "created_by": row["created_by"], "created_at": row["created_at"],
        "decided_by": row["decided_by"], "decided_at": row["decided_at"],
        "rejection_reason": row["rejection_reason"], "payment": payment,
    }


def load_request(db, org_id: str, request_id: str) -> dict:
    row = db.execute(_REQUEST_SQL + " AND r.id = ?", (org_id, request_id)).fetchone()
    if not row:
        raise not_found("Request")
    return _to_request(row)


def fund_balances(db, org_id: str, fund_id: str | None = None) -> list[dict]:
    """Balances derived from request rows (SPEC 3.2), in cents."""
    sql = """
        SELECT f.id AS fund_id, f.name, f.allocation_cents,
          COALESCE(SUM(CASE WHEN r.status = 'approved' THEN r.amount_cents END), 0) AS committed_cents,
          COALESCE(SUM(CASE WHEN r.status = 'paid' THEN r.amount_cents END), 0) AS paid_cents
        FROM funds f
        LEFT JOIN requests r ON r.org_id = f.org_id AND r.fund_id = f.id
        WHERE f.org_id = ?
    """
    params = [org_id]
    if fund_id is not None:
        sql += " AND f.id = ?"
        params.append(fund_id)
    rows = [dict(row) for row in db.execute(sql + " GROUP BY f.id ORDER BY f.id", params)]
    if fund_id is not None and not rows:
        raise not_found("Fund")
    for row in rows:
        row["available_cents"] = row["allocation_cents"] - row["committed_cents"] - row["paid_cents"]
    return rows


def list_participants(db, staff, args: dict) -> dict:
    rows = db.execute("SELECT id, name FROM participants WHERE org_id = ? ORDER BY id",
                      (staff["org_id"],))
    return {"participants": [{"participant_id": r["id"], "name": r["name"]} for r in rows]}


def list_funds(db, staff, args: dict) -> dict:
    rows = db.execute("SELECT id, name FROM funds WHERE org_id = ? ORDER BY id", (staff["org_id"],))
    return {"funds": [{"fund_id": r["id"], "name": r["name"]} for r in rows]}


def get_request(db, staff, args: dict) -> dict:
    return {"request": load_request(db, staff["org_id"], args["request_id"])}


def list_requests(db, staff, args: dict) -> dict:
    sql, params = _REQUEST_SQL, [staff["org_id"]]
    for field in ("status", "participant_id", "fund_id"):
        if field in args:
            sql += f" AND r.{field} = ?"
            params.append(args[field])
    return {"requests": [_to_request(r) for r in db.execute(sql + " ORDER BY r.rowid", params)]}


def get_funding_summary(db, staff, args: dict) -> dict:
    rows = fund_balances(db, staff["org_id"], args.get("fund_id"))
    keys = ("allocation", "committed", "paid", "available")

    def money(source) -> dict:
        return {key: format_cents(source[f"{key}_cents"]) for key in keys}

    totals = {f"{key}_cents": sum(row[f"{key}_cents"] for row in rows) for key in keys}
    return {
        "funds": [{"fund_id": r["fund_id"], "name": r["name"], **money(r)} for r in rows],
        "totals": money(totals),
    }
