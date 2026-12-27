"""Business errors returned to MCP clients (SPEC 5.3)."""


class DomainError(Exception):
    def __init__(self, code: str, message: str, *, retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable

    def to_dict(self) -> dict:
        return {"error": {"code": self.code, "message": self.message, "retryable": self.retryable}}


def invalid_input(message: str) -> DomainError:
    return DomainError("INVALID_INPUT", message)


def not_found(what: str) -> DomainError:
    # Never include the ID: a foreign record must look exactly like a missing one.
    return DomainError("NOT_FOUND", f"{what} not found.")


def invalid_state(message: str) -> DomainError:
    return DomainError("INVALID_STATE", message)
