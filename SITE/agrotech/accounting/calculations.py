from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


def safe_ratio(numerator: Decimal | int | float | None, denominator: Decimal | int | float | None) -> Decimal | None:
    if numerator is None or denominator is None:
        return None
    try:
        numerator_decimal = Decimal(numerator)
        denominator_decimal = Decimal(denominator)
    except (InvalidOperation, TypeError, ValueError):
        return None
    if denominator_decimal == 0:
        return None
    return (numerator_decimal / denominator_decimal) * Decimal("100")


def horizontal_variation(current: Decimal | None, previous: Decimal | None) -> Decimal | None:
    if current is None or previous is None or previous == 0:
        return None
    return ((current - previous) / abs(previous)) * Decimal("100")


def format_decimal(value: Decimal | None, places: int = 2) -> str:
    if value is None:
        return "n/d"
    quantizer = Decimal("1") if places == 0 else Decimal("1." + ("0" * places))
    formatted = value.quantize(quantizer)
    text = f"{formatted:,.{places}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def format_money(value: Decimal | None, unit: str = "R$ mil") -> str:
    return f"{format_decimal(value, 0)} {unit}" if value is not None else "n/d"


def format_percent(value: Decimal | None) -> str:
    return f"{format_decimal(value, 2)}%" if value is not None else "n/d"


def metric_row(label: str, value: Any, formula: str, source: str) -> dict[str, Any]:
    return {
        "label": label,
        "value": value,
        "formula": formula,
        "source": source,
    }

