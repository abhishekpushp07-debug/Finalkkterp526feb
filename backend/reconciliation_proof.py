"""Exportable arithmetic/lineage proof. Missing inputs never become invented zeroes."""
from decimal import Decimal, ROUND_HALF_UP
from typing import Any
from pydantic import BaseModel


class BalanceProof(BaseModel):
    entity_id: str
    label: str
    unit: str
    opening: float | None
    opening_introduced: float | None
    increases: float | None
    decreases: float | None
    closing: float | None
    calculated_closing: float | None
    difference: float | None
    status: str
    missing_history: list[Any]
    source_ids: list[str]
    equation: str = "Opening + opening introduced + increases − decreases = closing"


def balance_proof(entity_id, label, *, opening, increases, decreases, closing,
                  introduced=0, unit="INR", precision=2, missing=None, source_ids=None):
    quantum = Decimal(1).scaleb(-precision)
    def rounded(value):
        return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)) if value is not None else None
    opening, introduced, increases, decreases, closing = [rounded(value) for value in (opening, introduced, increases, decreases, closing)]
    values = [opening, introduced, increases, decreases, closing]
    complete = all(value is not None for value in values)
    calculated = rounded(Decimal(str(opening)) + Decimal(str(introduced)) + Decimal(str(increases)) - Decimal(str(decreases))) if complete else None
    difference = rounded(Decimal(str(closing)) - Decimal(str(calculated))) if complete else None
    status = "incomplete" if missing or not complete else "difference" if difference else "matched"
    return BalanceProof(entity_id=str(entity_id), label=label, unit=unit,
        opening=rounded(opening), opening_introduced=rounded(introduced), increases=rounded(increases),
        decreases=rounded(decreases), closing=rounded(closing), calculated_closing=calculated,
        difference=difference, status=status, missing_history=missing or [], source_ids=list(dict.fromkeys(source_ids or []))).model_dump()