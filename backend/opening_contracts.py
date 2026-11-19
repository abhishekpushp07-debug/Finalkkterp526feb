"""Dated opening balances are initial positions, never current income or expense."""
from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator
from supplier_settlement import money


KINDS = {
    "supplier_retention": {"label": "Supplier retention held", "collection": "parties", "permission": "finance.bill", "scope": "site", "unit": "money"},
    "supplier_tax": {"label": "Supplier withholding payable", "collection": "parties", "permission": "finance.bill", "scope": "site", "unit": "money"},
    "salary_arrears": {"label": "Salary arrears payable", "collection": "salary_staff", "permission": "finance.salary", "scope": "site", "unit": "money"},
    "loan_interest_due": {"label": "Prior interest payable", "collection": "loans_v2", "permission": "finance.loan", "scope": "source", "unit": "money"},
    "loan_interest_credit": {"label": "Prepaid interest carried forward", "collection": "loans_v2", "permission": "finance.loan", "scope": "source", "unit": "money"},
    "bank": {"label": "Bank balance", "collection": "bank_accounts", "permission": "masters.bank", "scope": "company", "unit": "money"},
    "wallet": {"label": "Cash wallet balance", "collection": "roznamcha_wallets", "permission": "finance.roznamcha", "scope": "source", "unit": "money"},
    "party": {"label": "Party payable / receivable", "collection": "parties", "permission": "masters.party", "scope": "site", "unit": "money"},
    "stock": {"label": "Material / item opening stock", "collection": "items", "permission": "operations.inventory", "scope": "site", "unit": "quantity"},
    "loan": {"label": "Loan principal carried forward", "collection": "loans_v2", "permission": "finance.loan", "scope": "source", "unit": "money"},
    "fd": {"label": "FD principal carried forward", "collection": "fd_master", "permission": "finance.fd_bg", "scope": "source", "unit": "money"},
    "staff_advance": {"label": "Staff advance carried forward", "collection": "parties", "permission": "finance.advance", "scope": "site", "unit": "money"},
    "government": {"label": "Government retention / recoverable", "collection": "sites", "permission": "finance.receipt", "scope": "site", "unit": "money"},
}


class OpeningDraft(BaseModel):
    kind: Literal["bank", "wallet", "party", "stock", "loan", "fd", "staff_advance", "government", "supplier_retention", "supplier_tax", "salary_arrears", "loan_interest_due", "loan_interest_credit"]
    entity_id: str = Field(min_length=1, max_length=128)
    site_id: Optional[str] = None
    effective_date: date
    amount: float = Field(gt=0, allow_inf_nan=False)
    direction: Literal["credit", "debit"] = "credit"
    quantity: Optional[float] = Field(default=None, gt=0, allow_inf_nan=False)
    wp_stage_id: Optional[str] = None
    unit: Optional[str] = Field(default=None, max_length=40)
    component: Literal["retention", "tds", "gst", "other"] = "other"
    retention_basis: Literal["earned", "deferred"] = "earned"
    reference: str = Field(min_length=1, max_length=200)
    notes: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def valid_values(self):
        if not self.reference.strip():
            raise ValueError("An opening source reference is required")
        if money(self.amount) != self.amount:
            raise ValueError("Amount must have at most two decimal places")
        if self.kind == "stock" and (self.quantity is None or round(self.quantity, 4) != self.quantity):
            raise ValueError("Stock requires a positive base-unit quantity, at most four decimal places")
        if self.kind not in ("party", "bank") and self.direction != "credit":
            raise ValueError("Debit direction applies only to a party balance or bank overdraft")
        return self


class OpeningPost(BaseModel):
    confirmed: Literal[True]


class OpeningReverse(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


def opening_signed(record, cutoff=None):
    """Materialized history is the sole owner when present; legacy field is fallback."""
    events = record.get("opening_events")
    if events is not None:
        return money(sum(e["amount"] for e in events if not cutoff or e["effective_date"] <= cutoff))
    effective = record.get("opening_date") or record.get("opening_balance_date")
    if effective and cutoff and str(effective)[:10] > cutoff:
        return 0.0
    value = money(record.get("opening_balance", 0))
    return -value if record.get("opening_balance_type") in ("dr", "debit") else value


def opening_expression(cutoff=None):
    eligible = {"$lte": ["$$e.effective_date", cutoff]} if cutoff else True
    legacy_date = {"$ifNull": ["$opening_date", {"$ifNull": ["$opening_balance_date", ""]}]}
    legacy = {"$cond": [{"$in": ["$opening_balance_type", ["dr", "debit"]]},
        {"$multiply": [-1, {"$ifNull": ["$opening_balance", 0]}]}, {"$ifNull": ["$opening_balance", 0]}]}
    if cutoff:
        legacy = {"$cond": [{"$lte": [legacy_date, cutoff]}, legacy, 0]}
    return {"$cond": [{"$isArray": "$opening_events"}, {"$sum": {"$map": {
        "input": {"$filter": {"input": "$opening_events", "as": "e", "cond": eligible}}, "as": "e", "in": "$$e.amount"}}}, legacy]}


def carried_fd_principal(fd, cutoff=None):
    if fd.get("funding_basis") == "opening_balance":
        return opening_signed(fd, cutoff)
    return 0 if fd.get("funding_basis") == "record_only" else money(fd["principal_amount"])


def opening_receipt(entry):
    """Calculation adapter only: no invented original receipt is inserted."""
    component = entry["component"]
    return {"id": entry["id"], "company_id": entry["company_id"], "site_id": entry["site_id"],
        "receipt_no": entry["reference"], "receipt_date": entry["effective_date"], "source_opening_balance_id": entry["id"],
        "receipt_contract_version": 2, "record_type": "original", "gross_amount": 0, "net_amount": 0,
        "recognized_revenue": 0, "deduction_expense": 0, "retention_basis": entry["retention_basis"],
        **{f"{key}_deduction": entry["amount"] if key == component else 0 for key in ("tds", "gst", "retention", "other")},
        **{f"{key}_treatment": "recoverable" for key in ("tds", "gst", "other")},
        "checked_status": entry.get("checked_status", "unchecked")}