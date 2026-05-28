from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class DreLine:
    document_id: str
    company: str
    year: int
    title: str
    account_code: str
    account_description: str
    normalized_account: str | None
    period_year: int
    period_label: str
    amount: Decimal | None
    unit: str
    basis: str
    page_number: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "company": self.company,
            "year": self.year,
            "title": self.title,
            "account_code": self.account_code,
            "account_description": self.account_description,
            "normalized_account": self.normalized_account,
            "period_year": self.period_year,
            "period_label": self.period_label,
            "amount": self.amount,
            "unit": self.unit,
            "basis": self.basis,
            "page_number": self.page_number,
        }

