"""Owner 2026-12-16 ("72 ghante"): a one-day entry may carry today or one of the 3 days before it (India time, the day turns at midnight);
the Owner and the Super Admin any day. Checked on the server in every save that names such a day (ENTRY_DATES), so no screen or app goes round it.
A new entry's day is checked as sent; an edit only when it changes the day. Future days keep their own rules. Not entry days (never checked):
due / return / maturity / cheque / break dates, salary months, rate or agreement terms, masters and opening setup."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException

DAYS = 3
IST = ZoneInfo("Asia/Kolkata")
ENTRY_DATES = {
    ("POST", "/api/challans"): ("challan_date",), ("PUT", "/api/challans/{challan_id}"): ("challan_date",),
    ("POST", "/api/bills"): ("bill_date",), ("POST", "/api/bills/invoice-group/create"): ("bill_date",), ("PUT", "/api/bills/{bill_id}"): ("bill_date",),
    ("POST", "/api/payments"): ("payment_date",), ("PUT", "/api/payments/{payment_id}"): ("payment_date",),
    ("POST", "/api/payments/{payment_id}/reverse"): ("reversal_date",), ("POST", "/api/payments/{payment_id}/deposit-forfeit"): ("forfeit_date",),
    ("POST", "/api/payments/{payment_id}/deposit-refund"): ("refund_date",),
    ("POST", "/api/expenses"): ("expense_date",), ("PUT", "/api/expenses/{expense_id}"): ("expense_date",), ("POST", "/api/daily-kharch/{expense_id}/reverse"): ("date",),
    ("POST", "/api/roznamcha/expense"): ("entry_date",), ("PUT", "/api/roznamcha/expenses/{expense_id}"): ("entry_date",),
    ("POST", "/api/roznamcha/expenses/{expense_id}/reverse"): ("date",), ("POST", "/api/roznamcha/transfer"): ("entry_date",),
    ("PUT", "/api/roznamcha/transfer/{transfer_id}"): ("entry_date",), ("POST", "/api/roznamcha/adjustment"): ("entry_date",),
    ("PUT", "/api/roznamcha/adjustment/{entry_id}"): ("entry_date",),
    ("POST", "/api/other-income/entries"): ("income_date",), ("PUT", "/api/other-income/entries/{entry_id}"): ("income_date",),
    ("POST", "/api/govt-receipts"): ("receipt_date",), ("PUT", "/api/govt-receipts/{receipt_id}"): ("receipt_date",),
    ("POST", "/api/govt-receipts/{receipt_id}/settlements"): ("date",), ("POST", "/api/govt-receipts/{receipt_id}/reverse"): ("date",),
    ("POST", "/api/govt-receipts/{receipt_id}/events/{event_id}/reverse"): ("date",),
    ("POST", "/api/govt-demand/entries"): ("entry_date",), ("PUT", "/api/govt-demand/entries/{bill_id}"): ("entry_date",),
    ("POST", "/api/p2/deals"): ("deal_date",), ("PUT", "/api/p2/deals/{deal_id}"): ("deal_date",), ("POST", "/api/p2/receipts"): ("receipt_date",),
    ("PUT", "/api/p2/receipts/{receipt_id}"): ("receipt_date",), ("POST", "/api/p2/receipts/{receipt_id}/cancel"): ("date",),
    ("POST", "/api/pc/entries"): ("pc_date",), ("PUT", "/api/pc/entries/{entry_id}"): ("pc_date",), ("POST", "/api/pc/entries/{entry_id}/reverse"): ("date",),
    ("POST", "/api/labour-register/entries"): ("entry_date",), ("PUT", "/api/labour-register/entries/{entry_id}"): ("entry_date",),
    ("POST", "/api/labour-register/bill"): ("bill_date",), ("POST", "/api/labour-register/kist-bill"): ("bill_date",),
    ("POST", "/api/labour-register/subcontract-bills"): ("bill_date",), ("PUT", "/api/labour-register/subcontract-bills/{bill_id}"): ("bill_date",),
    ("POST", "/api/trip-register/entries"): ("entry_date",), ("PUT", "/api/trip-register/entries/{entry_id}"): ("entry_date",),
    ("POST", "/api/trip-register/bill"): ("bill_date",), ("POST", "/api/kiraya-register/entries"): ("entry_date",),
    ("PUT", "/api/kiraya-register/entries/{entry_id}"): ("entry_date",), ("POST", "/api/kiraya-register/bill"): ("bill_date",),
    ("POST", "/api/fee-register/entries"): ("entry_date",), ("PUT", "/api/fee-register/entries/{bill_id}"): ("entry_date",),
    ("POST", "/api/inventory/grn"): ("grn_date",), ("POST", "/api/inventory/consumption"): ("consumption_date",),
    ("POST", "/api/inventory/consumptions/{consumption_id}/return"): ("return_date",), ("POST", "/api/inventory/adjustment"): ("adjustment_date",),
    ("POST", "/api/inventory/transfer"): ("transfer_date",), ("PUT", "/api/inventory/transactions/{transaction_id}"): ("txn_date",),
    ("POST", "/api/site-transfers"): ("transfer_date",), ("PUT", "/api/site-transfers/{transfer_id}"): ("transfer_date",),
    ("POST", "/api/site-transfers/{transfer_id}/receive"): ("receipt_date",), ("POST", "/api/site-transfers/{transfer_id}/return"): ("receipt_date",),
    ("POST", "/api/stock-count/sessions"): ("count_date",), ("PUT", "/api/stock-count/sessions/{session_id}"): ("count_date",),
    ("POST", "/api/staff-advances"): ("advance_date",), ("POST", "/api/staff-advances/{advance_id}/settle"): ("settlement_date",),
    ("POST", "/api/loans-v2/{loan_id}/disbursements"): ("date",), ("POST", "/api/loans-v2/{loan_id}/payments"): ("date",),
    ("PUT", "/api/loans-v2/{loan_id}/payments/{payment_id}"): ("date",), ("POST", "/api/loans-v2/{loan_id}/payments/{payment_id}/reverse"): ("date",),
    ("POST", "/api/loans-v2/{loan_id}/interest-refunds"): ("date",), ("POST", "/api/loans-v2/{loan_id}/close"): ("date",),
    ("POST", "/api/fd-bg/fd/{fd_id}/close"): ("close_date",), ("POST", "/api/fd-bg/bg/{bg_id}/charges"): ("charge_date",),
    ("POST", "/api/salary-v2/payments"): ("payment_date",), ("PUT", "/api/salary-v2/payments/{payment_id}"): ("payment_date",),
    ("POST", "/api/salary-v2/payments/{payment_id}/reverse"): ("reversal_date",), ("POST", "/api/salary-v2/bank-files/{file_id}/paid"): ("payment_date",),
    ("POST", "/api/salary-tds/deposits"): ("deposit_date",), ("PUT", "/api/salary-tds/deposits/{deposit_id}"): ("deposit_date",),
    ("POST", "/api/salary-tds/deposits/{deposit_id}/cancel"): ("cancel_date",),
    ("POST", "/api/supplier-settlements/bills/{bill_id}/retention"): ("effective_date",),
    ("POST", "/api/supplier-settlements/bills/{bill_id}/retention/{event_id}/reverse"): ("effective_date",),
    ("POST", "/api/supplier-settlements/bills/{bill_id}/withholding-remittances"): ("effective_date",),
    ("PUT", "/api/supplier-settlements/bills/{bill_id}/withholding-remittances/{remittance_id}"): ("effective_date",),
}


def today() -> date:
    return datetime.now(IST).date()


def unlimited(user: dict) -> bool:
    return bool(user.get("is_owner") or user.get("is_super_admin"))


def window(user: dict) -> dict:
    """What a form shows: the days it may take (`earliest` None = any day, Owner / Super Admin)."""
    now = today()
    return {"today": now.isoformat(), "earliest": None if unlimited(user) else (now - timedelta(days=DAYS)).isoformat(), "days": DAYS, "unlimited": unlimited(user)}


def refusal() -> HTTPException:
    now = today()
    start = now - timedelta(days=DAYS)
    span = f"{start.day}–{now.day} {now:%b}" if start.month == now.month else f"{start.day} {start:%b} – {now.day} {now:%b}"
    return HTTPException(400, f"Sirf aaj aur pichhle {DAYS} din ({span}) ki entry ho sakti hai. Isse purani entry Owner kar sakte hain.")


def too_old(user: dict, method: str, path: str, payload: dict) -> list[tuple[str, str]]:
    """(field, day) of this save that are before the window; none for the Owner / Super Admin or a save that names no entry day."""
    fields = ENTRY_DATES.get((method, path))
    if not fields or unlimited(user):
        return []
    earliest = (today() - timedelta(days=DAYS)).isoformat()
    sent = [(f, v[f][:10]) for v in payload.values() if isinstance(v, dict) for f in fields if isinstance(v.get(f), str) and len(v[f]) >= 10]
    return [(f, day) for f, day in sent if day < earliest]


def check_new(user: dict, method: str, path: str, payload: dict) -> None:
    """Before a new entry (POST) is saved."""
    if method == "POST" and too_old(user, method, path, payload):
        raise refusal()


def check_changed(user: dict, method: str, path: str, payload: dict, steps: list) -> None:
    """After an edit ran, before it is kept: a day the record already had is fine (old entries stay editable); a day moved before the window is not."""
    if method == "POST":
        return
    befores = [s["before"] for s in steps if s.get("before")]
    for field, day in too_old(user, method, path, payload):
        had = [b[field] for b in befores if b.get(field)] or [v for b in befores for k, v in b.items() if not k.endswith("_at")]
        if befores and day not in {str(v)[:10] for v in had}:   # the record's own day; never its created / updated time
            raise refusal()
