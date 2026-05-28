import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.accounting.calculations import horizontal_variation, safe_ratio


def test_safe_ratio_handles_division_by_zero():
    assert safe_ratio(Decimal("10"), Decimal("0")) is None


def test_safe_ratio_returns_percentage():
    assert safe_ratio(Decimal("25"), Decimal("100")) == Decimal("25.00")


def test_horizontal_variation_uses_absolute_previous_value():
    assert horizontal_variation(Decimal("150"), Decimal("100")) == Decimal("50.0")
    assert horizontal_variation(Decimal("-80"), Decimal("-100")) == Decimal("20.0")

