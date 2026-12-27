"""Tool names, descriptions and JSON schemas: the public contract (SPEC 5)."""

from dataclasses import dataclass

from .money import AMOUNT_PATTERN


def _object(properties: dict, optional: tuple = ()) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": [name for name in properties if name not in optional],
        "additionalProperties": False,
    }


def _array(items: dict) -> dict:
    return {"type": "array", "items": items}


def _nullable(schema: dict) -> dict:
    return {"anyOf": [schema, {"type": "null"}]}


STRING = {"type": "string"}
ID = {"type": "string", "minLength": 1, "maxLength": 64}
STATUS = {"type": "string", "enum": ["pending", "approved", "rejected", "paid"]}
MONEY = {"type": "string", "pattern": r"^[0-9]+\.[0-9]{2}$"}

AMOUNT_INPUT = {
    "type": "string",
    "pattern": f"^{AMOUNT_PATTERN}$",
    "description": 'USD as a decimal string, for example "300.00" for three hundred dollars.',
}
PURPOSE_INPUT = {"type": "string", "description": "What the assistance is for (1-500 characters)."}
REASON_INPUT = {"type": "string", "description": "Why it was rejected (1-500 characters)."}
KEY_PATTERN = r"[A-Za-z0-9_-]{8,128}"
KEY_INPUT = {
    "type": "string",
    "pattern": f"^{KEY_PATTERN}$",
    "description": "A unique value for this submission. Send the same value when retrying it.",
}

PARTICIPANT = _object({"participant_id": STRING, "name": STRING})
FUND = _object({"fund_id": STRING, "name": STRING})
PAYMENT = _object({"payment_id": STRING, "amount": MONEY, "recorded_by": STRING, "recorded_at": STRING})
REQUEST = _object({
    "request_id": STRING, "participant_id": STRING, "fund_id": STRING, "purpose": STRING,
    "amount": MONEY, "status": STATUS, "created_by": STRING, "created_at": STRING,
    "decided_by": _nullable(STRING), "decided_at": _nullable(STRING),
    "rejection_reason": _nullable(STRING), "payment": _nullable(PAYMENT),
})
BALANCE = {"allocation": MONEY, "committed": MONEY, "paid": MONEY, "available": MONEY}
FUND_BALANCE = _object({"fund_id": STRING, "name": STRING, **BALANCE})
COMMAND_RESULT = _object({"request": REQUEST, "replayed": {"type": "boolean"}})


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_schema: dict
    output_schema: dict
    writes: bool = False


TOOLS = {tool.name: tool for tool in (
    Tool("list_participants", "List participants in your nonprofit.",
         _object({}), _object({"participants": _array(PARTICIPANT)})),
    Tool("list_funds", "List funds you can request against.",
         _object({}), _object({"funds": _array(FUND)})),
    Tool("create_request", "Submit a pending assistance request. Reserves no money.",
         _object({"participant_id": ID, "fund_id": ID, "purpose": PURPOSE_INPUT,
                  "amount": AMOUNT_INPUT, "idempotency_key": KEY_INPUT}),
         COMMAND_RESULT, writes=True),
    Tool("approve_request", "Approve a pending request and reserve its amount.",
         _object({"request_id": ID}), COMMAND_RESULT, writes=True),
    Tool("reject_request", "Reject a pending request.",
         _object({"request_id": ID, "reason": REASON_INPUT}, optional=("reason",)),
         COMMAND_RESULT, writes=True),
    Tool("record_payment",
         "Record the full simulated payment for an approved request. Moves no real money.",
         _object({"request_id": ID}), COMMAND_RESULT, writes=True),
    Tool("get_request", "Get one request and its status.",
         _object({"request_id": ID}), _object({"request": REQUEST})),
    Tool("list_requests", "List requests, oldest first, with optional filters.",
         _object({"status": STATUS, "participant_id": ID, "fund_id": ID},
                 optional=("status", "participant_id", "fund_id")),
         _object({"requests": _array(REQUEST)})),
    Tool("get_funding_summary", "Allocation, committed, paid and available amounts per fund.",
         _object({"fund_id": ID}, optional=("fund_id",)),
         _object({"funds": _array(FUND_BALANCE), "totals": _object(BALANCE)})),
)}
