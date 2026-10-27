"""Shared input and checked-state semantics for source-linked financial corrections."""
from datetime import date, datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from fastapi import HTTPException
from supplier_settlement import money


class SourceCorrection(BaseModel):
    action: str
    date: date
    reason: str = Field(min_length=3, max_length=500)
    target_id: Optional[str] = None
    amount: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    interest: float = Field(default=0, ge=0, allow_inf_nan=False)
    principal_loss: float = Field(default=0, ge=0, allow_inf_nan=False)

    @field_validator("amount", "interest", "principal_loss")
    @classmethod
    def paise(cls, value):
        if value is not None and value != money(value):
            raise ValueError("Amounts must use at most two decimal places")
        return value

    @field_validator("reason")
    @classmethod
    def meaningful(cls, value):
        if len(value.strip()) < 3:
            raise ValueError("Enter the correction reason")
        return value.strip()


class SourceCorrectionResponse(BaseModel):
    message: str
    result: dict


def recheck_update(values):
    return {"$set": {**values, "checked_status": "unchecked", "updated_at": datetime.now(timezone.utc).isoformat()},
            "$unset": {"checked_by": "", "checked_at": "", "opened_by": "", "first_opened_at": ""}}


def dated(req, minimum):
    when = req.date.isoformat()
    if when < minimum:
        raise HTTPException(409, f"Correction must be on or after the latest source event: {minimum}")
    return when