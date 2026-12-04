"""Validated loan commands. Financial constraints apply before all writes."""
from datetime import date as Date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from loan_calculations import rounded

Frequency = Literal["MONTHLY", "QUARTERLY", "HALF_YEARLY", "YEARLY"]


class LoanCommand(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    @field_validator("start_date", "date", "effective_date", check_fields=False)
    @classmethod
    def iso_date(cls, value):
        return Date.fromisoformat(value).isoformat() if value is not None else value

    @field_validator("principal_amount", "amount", "amount_total", "allocation_interest", "allocation_principal", "interest_due_override", check_fields=False)
    @classmethod
    def whole_paise(cls, value):
        if value is not None and rounded(value) != value:
            # Compare decimal strings, not binary float representations.
            from decimal import Decimal
            if rounded(value) != Decimal(str(value)):
                raise ValueError("Amounts must have at most two decimal places")
        return value


class LoanCreateReq(LoanCommand):
    lender_type: Literal["BANK", "PARTY"] = "PARTY"
    lender_bank_id: Optional[str] = None
    lender_party_id: Optional[str] = None
    loan_name: Optional[str] = None
    start_date: str
    principal_amount: float = Field(gt=0)
    principal_basis: Literal["drawdowns", "opening_balance"] = "drawdowns"
    interest_rate: float = Field(ge=0)
    interest_frequency: Frequency = "MONTHLY"
    repayment_type: str = "INTEREST_ONLY"
    day_count_convention: Literal["ACTUAL/365", "ACTUAL/360", "30/360"] = "ACTUAL/365"
    tenure_months: Optional[int] = Field(default=None, ge=1, le=600)
    site_id: Optional[str] = None
    bank_account_id: Optional[str] = None
    notes: Optional[str] = None


class LoanUpdateReq(LoanCommand):
    interest_rate: Optional[float] = Field(default=None, ge=0)
    interest_frequency: Optional[Frequency] = None
    status: Optional[str] = None
    tenure_months: Optional[int] = Field(default=None, ge=1, le=600)
    notes: Optional[str] = None


class DisbReq(LoanCommand):
    date: str
    amount: float = Field(gt=0)
    bank_account_id: Optional[str] = None
    is_cash: bool = False   # cash received goes into the Factory Cash Wallet
    reference: Optional[str] = None
    remarks: Optional[str] = None


class PayReq(LoanCommand):
    date: str
    amount_total: float = Field(gt=0)
    allocation_interest: Optional[float] = Field(default=None, ge=0)
    allocation_principal: Optional[float] = Field(default=None, ge=0)
    linked_schedule_id: Optional[str] = None
    bank_account_id: Optional[str] = None
    pay_from_wallet_id: Optional[str] = None   # cash kisht from this wallet; empty = Factory Cash
    remarks: Optional[str] = None

    @model_validator(mode="after")
    def allocation_total(self):
        principal = rounded(self.allocation_principal or 0)
        interest = rounded(self.allocation_interest) if self.allocation_interest is not None else rounded(self.amount_total) - principal
        if interest < 0 or principal + interest != rounded(self.amount_total):
            raise ValueError("Interest and principal allocations must equal amount_total")
        self.allocation_interest, self.allocation_principal = float(interest), float(principal)
        return self


class PayEditReq(PayReq):
    correction_reason: Optional[str] = Field(None, max_length=500)


class OverrideReq(LoanCommand):
    interest_due_override: float = Field(ge=0)
    reason: str = Field(min_length=1)
    effective_date: Optional[str] = None


class DatedReason(LoanCommand):
    date: str
    reason: str = Field(min_length=3, max_length=1000)

    @field_validator("reason")
    @classmethod
    def not_blank(cls, value):
        if len(value.strip()) < 3:
            raise ValueError("A meaningful reason is required")
        return value.strip()


class RateReq(DatedReason):
    interest_rate: float = Field(ge=0)


class RefundReq(DatedReason):
    amount: float = Field(gt=0)
    bank_account_id: Optional[str] = None
    linked_schedule_id: Optional[str] = None