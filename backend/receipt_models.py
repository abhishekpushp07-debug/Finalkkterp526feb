"""Explicit new receipt contract; historical classifications are not rewritten."""
from datetime import date
from decimal import Decimal
from typing import Literal, Optional, Any
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ReceiptInput(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="forbid")

    @field_validator("receipt_date", "date", check_fields=False)
    @classmethod
    def valid_date(cls, value):
        return date.fromisoformat(value).isoformat()

    @field_validator("gross_amount", "net_amount", "expected_amount", "tds_deduction", "gst_deduction", "retention_deduction", "other_deduction", "amount",
                     "seigniorage_fee", "time_extension_charge", "labour_cess", "ra_bill_gst", check_fields=False)
    @classmethod
    def paise(cls, value):
        if value is not None and (value < 0 or Decimal(str(value)).quantize(Decimal("0.01")) != Decimal(str(value))):
            raise ValueError("Use nonnegative amounts with at most two decimal places")
        return value


class GovtReceiptRequest(ReceiptInput):
    receipt_date: str
    site_id: str
    ra_bill_no: Optional[str] = Field(None, max_length=150)
    expected_amount: Optional[float] = None
    gross_amount: float = Field(gt=0)
    tds_deduction: float = 0
    gst_deduction: float = 0
    retention_deduction: float = 0
    other_deduction: float = 0
    # Named parts of other_deduction (owner 2026-11-29): shown on the receipt; every total keeps reading other_deduction.
    seigniorage_fee: float = 0
    time_extension_charge: float = 0
    labour_cess: float = 0
    # Owner 9 Dec: Time Extension is a penalty (kharcha, never back) or held back by the department (like retention:
    # no kharcha, income only when it comes back; forfeited = no profit change). Old / unchosen = penalty.
    time_extension_basis: Literal["penalty", "held"] = "penalty"
    time_extension_due_date: Optional[str] = Field(None, pattern=r"^(\d{4}-\d{2}-\d{2})?$")  # blank = not known (may never come)
    net_amount: float
    ra_bill_gst: float | None = None   # 1M.1 GST inside the RA bill gross: only for the GST Return Sheet (no income / kharcha / pending change)
    ra_gst_mode: Optional[Literal["inside", "added"]] = None   # R-BUG-131: how the GST was entered, so an edit reopens the same way
    ra_gst_rate: Optional[float] = Field(None, gt=0, le=100)     # the % picked or typed (blank = a typed GST amount)
    # Owner rule: deductions are kharcha on the receipt date; retention is income only when it comes.
    tds_treatment: Literal["expense"] = "expense"
    gst_treatment: Literal["expense"] = "expense"
    other_treatment: Literal["expense"] = "expense"
    retention_basis: Literal["deferred"] = "deferred"
    retention_due_date: Optional[str] = Field(None, pattern=r"^(\d{4}-\d{2}-\d{2})?$")  # blank = the site's date
    retention_kind: Optional[Literal["security"]] = None   # R-BUG-150: the held money is a Security Deposit (own Tally ledger); blank = retention
    payment_mode: Literal["cheque", "neft"] = "cheque"
    cheque_no: Optional[str] = Field(None, max_length=150)
    bank_account_id: Optional[str] = None
    remarks: Optional[str] = Field(None, max_length=2000)

    @model_validator(mode="after")
    def exact_net(self):
        deductions = sum(Decimal(str(getattr(self, f"{key}_deduction"))) for key in ("tds", "gst", "retention", "other"))
        if Decimal(str(self.gross_amount)) - deductions != Decimal(str(self.net_amount)):
            raise ValueError("Net must exactly equal gross minus all deductions")
        if sum(Decimal(str(v)) for v in (self.seigniorage_fee, self.time_extension_charge, self.labour_cess)) > Decimal(str(self.other_deduction)):
            raise ValueError("Royalty / Seigniorage, Penalty / Time Extension and Labour Cess are part of Other Deduction (non-refundable) and cannot be more than it")
        if self.ra_bill_gst is not None and self.ra_bill_gst > self.gross_amount:
            raise ValueError("RA bill ka GST gross se zyada nahi ho sakta")
        if self.expected_amount is not None and self.expected_amount < self.gross_amount:
            raise ValueError("Expected gross cannot be below this certified gross")
        if self.net_amount and (not self.bank_account_id or not (self.cheque_no or "").strip()):
            raise ValueError("A receiving bank and transfer/cheque reference are required")
        return self


class GovtReceiptEdit(GovtReceiptRequest):
    correction_reason: Optional[str] = Field(None, max_length=500)


class RaBillGst(ReceiptInput):
    ra_bill_gst: float | None = None
    ra_gst_rate: Optional[float] = Field(None, gt=0, le=100)   # R-BUG-185: the % the detail card used (blank = a typed GST amount)
    ra_gst_mode: Optional[Literal["inside", "added"]] = None   # R-BUG-202: an unchanged card keeps the way it was entered


class ReceiptAction(ReceiptInput):
    date: str
    reason: str = Field(min_length=3, max_length=1000)
    reference: str = Field(min_length=1, max_length=150)

    @field_validator("reason", "reference")
    @classmethod
    def meaningful(cls, value, info):
        if len(value.strip()) < (3 if info.field_name == "reason" else 1):
            raise ValueError("A meaningful reference/reason is required")
        return value.strip()


class DeductionSettlement(ReceiptAction):
    component: Literal["tds", "gst", "retention", "other", "time_extension"]
    kind: Literal["collection", "writeoff"]
    amount: float = Field(gt=0)
    bank_account_id: Optional[str] = None
    other_part: Optional[Literal["labour_cess", "royalty", "penalty", "other"]] = None   # plan 10 Dec: which part of 'Other' came back


class ReceiptResult(BaseModel):
    model_config = ConfigDict(extra="allow")
    message: str


class ReceiptPositionResult(BaseModel):
    receipt_id: str
    as_of: str
    balances: dict[str, float]
    refund_pending: dict[str, float] = {}
    cash_received: float
    revenue_recognized: float
    expense_recognized: float
    status: str
    events: list[dict[str, Any]]