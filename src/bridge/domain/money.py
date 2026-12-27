"""Exact USD amounts: integer cents inside, decimal strings outside (SPEC 3.3, 4)."""

import re

from ..errors import invalid_input

AMOUNT_PATTERN = r"(0|[1-9][0-9]{0,8})(\.[0-9]{1,2})?"


def parse_cents(text: str) -> int:
    # fullmatch, because "$" also matches before a trailing newline.
    match = re.fullmatch(AMOUNT_PATTERN, text)
    if not match:
        raise invalid_input('amount must be a decimal string such as "300.00".')
    dollars, fraction = match.group(1), (match.group(2) or ".")[1:]
    cents = int(dollars) * 100 + int(fraction.ljust(2, "0"))
    if cents <= 0:
        raise invalid_input("amount must be greater than zero.")
    return cents


def format_cents(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"
