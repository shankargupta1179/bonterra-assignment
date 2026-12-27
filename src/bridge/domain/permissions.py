"""Which roles may call which tool (SPEC 6)."""

from ..errors import DomainError

CASE_WORKER = "case_worker"
PROGRAM_MANAGER = "program_manager"
FINANCE = "finance"
ALL_ROLES = frozenset({CASE_WORKER, PROGRAM_MANAGER, FINANCE})

ALLOWED_ROLES = {
    "list_participants": ALL_ROLES,
    "list_funds": ALL_ROLES,
    "create_request": frozenset({CASE_WORKER}),
    "approve_request": frozenset({PROGRAM_MANAGER}),
    "reject_request": frozenset({PROGRAM_MANAGER}),
    "record_payment": frozenset({FINANCE}),
    "get_request": ALL_ROLES,
    "list_requests": ALL_ROLES,
    "get_funding_summary": ALL_ROLES,
}


def require_role(tool: str, role: str) -> None:
    if role not in ALLOWED_ROLES[tool]:
        raise DomainError("FORBIDDEN", f"Your role may not use {tool}.")
