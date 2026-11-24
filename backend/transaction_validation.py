"""Validation shared by create and edit; invalid money must never reach storage."""
import math
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from pydantic import BaseModel, Field, model_validator


class NonNegativeAmounts(BaseModel):
    correction_reason: str | None = Field(default=None, max_length=500)
    @model_validator(mode="after")
    def check_financial_values(self):
        for field in type(self).model_fields:
            value = getattr(self, field)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if not math.isfinite(value) or value < 0:
                    raise ValueError(f"{field} must be a finite, non-negative number")
        return self


def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


CHARGE_GST = ("transport_gst_percent", "labour_gst_percent", "other_gst_percent")


def charge_gst(source):
    """GST % the operator put on each charge; 0 = that charge carries no GST. `source` is a request or a saved entry."""
    read = source.get if isinstance(source, dict) else lambda field: getattr(source, field, 0)
    return {field: float(read(field) or 0) for field in CHARGE_GST}


def validate_invoice(request, *, is_bill=False):
    """Validate supplied arithmetic at paise precision, including per-line tax.

    Tax jurisdiction/basis is not inferred here. GST and charges are explicit
    fields; their sum must agree with the document total. Omitted line amounts
    are computed, never interpreted as zero-priced received material.
    """
    subtotal = Decimal("0")
    line_tax = Decimal("0")
    for index, line in enumerate(request.line_items, 1):
        if not line.item_name.strip():
            raise HTTPException(400, f"Line {index}: item_name is required")
        amount = money(Decimal(str(line.quantity)) * Decimal(str(line.rate)))
        if "amount" in line.model_fields_set and money(line.amount) != amount:
            raise HTTPException(400, f"Line {index}: amount must equal quantity × rate ({amount})")
        line.amount = float(amount)
        subtotal += amount
        if is_bill:
            if line.track_inventory is None:
                # Selecting a material master opts in to physical stock. Free-text
                # service charges are financial lines, not imaginary stock units.
                line.track_inventory = bool(line.item_id)
            tax = money(amount * Decimal(str(line.tax_percent)) / 100)
            if "tax_amount" in line.model_fields_set and money(line.tax_amount) != tax:
                raise HTTPException(400, f"Line {index}: tax_amount must equal {tax}")
            if "total_amount" in line.model_fields_set and money(line.total_amount) != amount + tax:
                raise HTTPException(400, f"Line {index}: total_amount must equal {amount + tax}")
            line.tax_amount, line.total_amount = float(tax), float(amount + tax)
            line_tax += tax
    if is_bill and "subtotal" in request.model_fields_set and money(request.subtotal) != subtotal:
        raise HTTPException(400, f"subtotal must equal line amounts ({subtotal})")
    discount, gst = money(request.discount_amount), money(request.gst_amount)
    if discount > subtotal:
        raise HTTPException(400, "discount_amount cannot exceed subtotal")
    charges = sum((money(getattr(request, field)) for field in ("transport_charge", "labour_charge", "other_charge")), Decimal("0"))
    grand = subtotal - discount + charges + gst + line_tax
    # Stored to the paisa, so the parts of an entry always add up to its total.
    request.discount_amount, request.gst_amount = float(discount), float(gst)
    if "grand_total" in request.model_fields_set and money(request.grand_total) != grand:
        raise HTTPException(400, f"Grand total mismatch: expected {grand}")
    request.grand_total = float(grand)
    if is_bill:
        request.subtotal = float(subtotal)
        request.tax_amount = float(line_tax + gst)
        request.total_amount = float(subtotal)
        if request.retention_amount > request.grand_total:
            raise HTTPException(400, "retention_amount cannot exceed grand_total")
        if request.due_date and request.due_date < request.bill_date:
            raise HTTPException(400, "due_date cannot be before bill_date")