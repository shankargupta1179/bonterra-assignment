"""Single entry point for every tool call, applying the SPEC 3.5 check order."""

import logging
import sqlite3

from jsonschema import Draft202012Validator

from ..errors import DomainError, invalid_input
from ..storage import database
from . import commands, queries
from .contracts import TOOLS
from .permissions import require_role

log = logging.getLogger("bridge")

_VALIDATORS = {name: Draft202012Validator(tool.input_schema) for name, tool in TOOLS.items()}


_FIELD_HELP = {
    "amount": 'amount must be a positive number of dollars written as text, with at most two '
              'decimal places, for example "300.00". No minus sign, commas or currency symbol.',
    "idempotency_key": "idempotency_key must be 8 to 128 characters: letters, digits, '_' or '-'.",
    "status": "status must be one of: pending, approved, rejected, paid.",
}


def _explain(tool, error) -> str:
    """Turn a schema failure into a sentence a person can act on."""
    allowed = tool.input_schema["properties"]
    if error.validator == "required":
        missing = [f for f in tool.input_schema["required"] if f not in error.instance]
        return f"Missing required input: {', '.join(missing)}."
    if error.validator == "additionalProperties":
        expected = ", ".join(allowed) or "no inputs"
        return f"Unknown input. {tool.name} accepts: {expected}."
    if not error.path:
        return "The inputs must be an object of named values."
    field = str(error.path[0])
    if field in _FIELD_HELP:
        return _FIELD_HELP[field]
    if error.validator == "type":
        return f"{field} must be text."
    return f"{field} must be 1 to 64 characters."


class Service:
    """Runs tools for one fixture identity. The identity is never taken from arguments."""

    def __init__(self, db_path, staff_id: str | None, *, before_approve_write=None):
        self.db_path = db_path
        self.staff_id = staff_id
        self._before_approve_write = before_approve_write

    def call(self, name: str, args: dict | None = None) -> dict:
        args = {} if args is None else args
        request_id = args.get("request_id") if isinstance(args, dict) else None
        try:
            result = self._run(name, args)
        except DomainError as error:
            self._log(name, request_id, error.code)
            raise
        except sqlite3.OperationalError as error:
            if database.is_busy(error):
                self._log(name, request_id, "BUSY")
                raise DomainError("BUSY", "The database is busy. Retry.", retryable=True) from None
            log.exception("tool=%s failed", name)
            raise DomainError("INTERNAL", "Unexpected error.") from None
        except Exception:
            log.exception("tool=%s failed", name)
            raise DomainError("INTERNAL", "Unexpected error.") from None
        self._log(name, request_id or result.get("request", {}).get("request_id"), "OK")
        return result

    def _log(self, tool, request_id, outcome) -> None:
        # IDs and outcomes only: no names or purpose text (SPEC 7). %r stops log injection.
        log.info("tool=%r staff=%r request=%r outcome=%s", tool, self.staff_id, request_id, outcome)

    def _run(self, name: str, args: dict) -> dict:
        tool = TOOLS.get(name)
        if tool is None:
            raise invalid_input("Unknown tool.")
        error = next(_VALIDATORS[name].iter_errors(args), None)
        if error:
            raise invalid_input(_explain(TOOLS[name], error))

        with database.transaction(self.db_path, write=tool.writes) as db:
            staff = database.find_staff(db, self.staff_id)
            if staff is None:
                raise DomainError("UNAUTHENTICATED", "Unknown identity.")
            require_role(name, staff["role"])
            handler = getattr(commands if tool.writes else queries, name)
            if name == "approve_request":
                return handler(db, staff, args, before_write=self._before_approve_write)
            return handler(db, staff, args)
