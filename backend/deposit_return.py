"""Plan 10 Dec pocket 4: a jama's 'wapsi ki ummeed ki tareekh' and its overdue follow-up. Sirf jaankari: the date never changes
kharcha, munafa or baaki. New EMD / Security need it; Kiraya / Doosra jama may leave it empty; old jama show 'Tareekh pata nahi'.
Changing it later keeps a history (who, when, old -> new) and does not reopen Checking."""
from datetime import UTC, datetime
from datetime import date as Date
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db
from supplier_settlement import money

NEEDS_DATE = ("security", "emd")


def today_ist():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def clean(value):
    if value in (None, ""):
        return None
    try:
        return Date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        raise HTTPException(400, "Wapsi ki tareekh sahi nahi (YYYY-MM-DD)") from None


def check(value, paid_on, kind, required):
    day = clean(value)
    if required and kind in NEEDS_DATE and not day:
        raise HTTPException(400, "EMD / Security jama par wapsi ki ummeed ki tareekh zaroori hai")
    if day and paid_on and day < str(paid_on)[:10]:
        raise HTTPException(400, "Wapsi ki tareekh jama ki tareekh se pehle nahi ho sakti")
    return day


def standing(due_on, left, as_of):
    """Overdue = the date has passed and money is still to come back (counted from today, India time)."""
    if not due_on:
        return {"due_state": "unknown", "overdue_days": 0, "due_text": "Tareekh pata nahi"}
    if left > 0 and due_on < as_of:
        days = (Date.fromisoformat(as_of) - Date.fromisoformat(due_on)).days
        return {"due_state": "overdue", "overdue_days": days, "due_text": f"{days} din overdue"}
    return {"due_state": "upcoming", "overdue_days": 0, "due_text": f"Wapsi {due_on}"}


class ReturnDateRequest(BaseModel):
    expected_return_date: Optional[str] = Field(default=None, max_length=10)
    note: str = Field(default="", max_length=200)


EDITOR_SKIP = {"expected_return_date", "correction_reason", "allocations"}
BLANK = (None, "", 0, [])


def only_return_date(before, request):
    """R-BUG-177: the payment editor changed nothing but the jama's return date -> the small informational save (Checking stays)."""
    sent = request.model_fields_set
    if before.get("payment_purpose") != "deposit" or "expected_return_date" not in sent or clean(request.expected_return_date) == before.get("expected_return_date"):
        return False
    for key in sent - EDITOR_SKIP:
        new = getattr(request, key)
        old = (before.get("party_bank") or {}).get("id") if key == "party_bank_account_id" else before.get(key)
        if key == "payment_kind":
            new, old = new or "payment", old or "payment"
        same = set(new or []) == set(old or []) if key == "bill_references" else new == old or (new in BLANK and old in BLANK)
        if not same:
            return False
    return True


async def set_return_date(payment_id, request, user):
    from deposit_refunds import live_deposit
    cid = user["company_id"]
    deposit = await live_deposit(user, payment_id)
    if deposit.get("reversal_id") or deposit.get("status") == "reversed":
        raise HTTPException(409, "Reverse hua jama cancel hai; uski tareekh nahi badalti")
    before = deposit.get("expected_return_date")
    day = check(request.expected_return_date, deposit["payment_date"], deposit.get("deposit_kind"), required=bool(before))
    if day == before:
        return {"payment_id": payment_id, "expected_return_date": day, "changed": False, "history": deposit.get("return_date_history") or []}
    entry = {"at": datetime.now(UTC).isoformat(), "by": user["id"], "by_name": user.get("name") or "", "from": before, "to": day,
             "note": " ".join((request.note or "").split())}
    await db.payments.update_one({"company_id": cid, "id": payment_id}, {"$set": {"expected_return_date": day}, "$push": {"return_date_history": entry}})
    await create_audit_log(cid, "payment", payment_id, "return_date", user["id"], user.get("name") or "",
                           before_data={"expected_return_date": before}, after_data={"expected_return_date": day, "note": entry["note"]})
    return {"payment_id": payment_id, "expected_return_date": day, "changed": True, "history": [*(deposit.get("return_date_history") or []), entry]}


async def edit_history(cid, payment_id, before, after, user):
    """A date changed through the full payment edit is written in the same history."""
    if (before or None) != (after or None):
        await db.payments.update_one({"company_id": cid, "id": payment_id}, {"$push": {"return_date_history": {
            "at": datetime.now(UTC).isoformat(), "by": user["id"], "by_name": user.get("name") or "", "from": before, "to": after, "note": "Payment edit"}}})


async def overdue(user, site_ids=None, party_id=None):
    """Every jama overdue today for the sites this person may see (optionally one party): count, amount, oldest first."""
    from jama_book import jama_rows
    from transaction_queries import site_scope
    from ca_book.lens import of_any
    allowed = site_scope(user, site_ids).get("site_id", {}).get("$in")
    sites = allowed or await db.sites.distinct("id", {"company_id": user["company_id"]})
    shared = (of_any(user) or {}).get("site_ids")
    if shared:   # plan 10 Dec: a CA secret link sees only the overdue jama of the sites shared with it
        sites = [s for s in sites if s in set(shared)]
    lens = of_any(user) or {}
    lo, hi = lens.get("date_from") or "", lens.get("date_to") or "9999"   # R-BUG-216: a CA link sees only jama of its shared period
    upto = min(today_ist(), hi)   # R-BUG-231: refunds after the shared period never show through the link; R-BUG-249: overdue still counted as of today
    rows = [r for r in await jama_rows(user["company_id"], sites, upto, today_ist()) if r["due_state"] == "overdue" and (not party_id or r["party_id"] == party_id)
            and lo <= (r["date"] or "") <= hi]
    rows.sort(key=lambda r: (-r["overdue_days"], r["date"]))
    return {"count": len(rows), "amount": money(sum(r["amount"] for r in rows)), "oldest_days": rows[0]["overdue_days"] if rows else 0,
            "as_of": today_ist(), "amounts_upto": upto, "rows": [{k: r[k] for k in ("source_id", "reference", "party", "party_id", "kind", "date", "expected_return_date",
                                                              "overdue_days", "due_text", "amount", "site_id")} for r in rows[:50]]}
