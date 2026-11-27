from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class AdvanceCreate(BaseModel):
    advance_date: str
    staff_party_id: str
    site_id: str | None = None
    amount: float = Field(gt=0, allow_inf_nan=False)
    bank_account_id: str | None = None
    is_cash: bool = True
    pay_from_wallet_id: str | None = None   # cash advance from this wallet; empty = Factory Cash
    purpose: str | None = None
    remarks: str | None = None

    @field_validator("advance_date")
    @classmethod
    def valid_date(cls, value):
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError("Use YYYY-MM-DD")
        return value

    @field_validator("amount")
    @classmethod
    def currency_precision(cls, value):
        if round(value, 2) != value:
            raise ValueError("Use at most two decimal places")
        return value


class AdvanceSettlement(BaseModel):
    settlement_date: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    settlement_type: Literal["cash_refund", "bank_refund", "salary_recovery"]
    bank_account_id: str | None = None
    salary_slip_id: str | None = None
    remarks: str = Field(min_length=3, max_length=500)

    _date = field_validator("settlement_date")(classmethod(AdvanceCreate.valid_date.__func__))
    _amount = field_validator("amount")(classmethod(AdvanceCreate.currency_precision.__func__))