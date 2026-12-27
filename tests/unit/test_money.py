import pytest

from bridge.domain.money import format_cents, parse_cents
from bridge.errors import DomainError


@pytest.mark.parametrize("text,cents", [
    ("300", 30000), ("300.5", 30050), ("300.05", 30005), ("0.01", 1), ("999999999.99", 99999999999),
])
def test_ac12_parses_exact_cents(text, cents):
    assert parse_cents(text) == cents


@pytest.mark.parametrize("text", [
    "0", "0.00", "-1", "+1", "1.005", "1e3", "1,000", "300\n", " 300", "007", ".5", "5.", "",
    "1000000000", "NaN", "٣",
])
def test_ac11_rejects_bad_amounts(text):
    with pytest.raises(DomainError) as caught:
        parse_cents(text)
    assert caught.value.code == "INVALID_INPUT"


def test_formats_two_places():
    assert [format_cents(c) for c in (0, 5, 970000)] == ["0.00", "0.05", "9700.00"]
