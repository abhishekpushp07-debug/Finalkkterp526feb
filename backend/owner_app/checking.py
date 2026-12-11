"""Pipeline v4 Pocket 12: Checking from the app, through the website's own Checking (/checking): the same waiting list, the same 30-second
review clock (open), the same Check / Flag / Reject rules (a reason for Flag and Reject, the confirm box for Check, nobody checks his own
entry, a second opinion where the website asks for one). Every result goes to the website's own history."""
from fastapi import HTTPException

from .create import KEY
from .inner import fail, reason

NUMBER = ("challan_no", "bill_no", "payment_no", "expense_no", "receipt_no", "advance_no", "deal_no", "entry_no", "slip_no", "_ref")
DATE = ("challan_date", "bill_date", "payment_date", "expense_date", "receipt_date", "deal_date", "entry_date", "date")
AMOUNT = ("grand_total", "net_amount", "amount", "amount_received", "bill_amount", "total_amount", "_amount")
PARTY = ("party_name", "counterparty_name", "paid_to", "staff_name")
STATUSES = ("checked", "flagged", "rejected")


def first(row, keys):
    return next((row[k] for k in keys if row.get(k) not in (None, "")), None)


def card(row, user):
    return {"module": row["_module"], "id": row["id"], "type": row.get("_label") or row["_module"], "number": first(row, NUMBER),
            "date": first(row, DATE) or (row.get("created_at") or "")[:10], "site": row.get("site_name"), "party": first(row, PARTY),
            "amount": first(row, AMOUNT), "remarks": row.get("remarks"), "by": row.get("operator_name"), "at": row.get("created_at"),
            "status": row.get("checked_status"), "flag_reason": row.get("flag_reason"), "flagged_by": row.get("flagged_by_name"),
            "own": row.get("created_by") == user["id"]}


async def waiting(reader, user, kind=None, search=None, page=1, limit=25):
    """The website's own waiting list (newest first), page by page; `own` = made by this person (the website does not let him check it)."""
    limit = max(1, min(int(limit or 25), 100))
    page = max(1, int(page or 1))
    data = await reader.get("/api/checking/pending", {"light": "true", "newest": "true", "module": kind, "search": search})
    rows = data.get("entries") or []
    cards = [card(r, user) for r in rows[(page - 1) * limit: page * limit]]
    return {"total": data.get("total", len(rows)), "page": page, "limit": limit, "next": page + 1 if page * limit < len(rows) else None,
            "types": [{"key": t["key"], "name": t["label"], "count": t.get("count", 0)} for t in data.get("types") or []],
            "entries": cards}


def facts(entry):
    out = [("Number", first(entry, NUMBER), "text"), ("Date", first(entry, DATE), "date"), ("Site", entry.get("site_name"), "text"),
           ("Party", first(entry, PARTY), "text"), ("Amount", first(entry, AMOUNT), "money2"), ("Remarks", entry.get("remarks") or entry.get("notes"), "text"),
           ("Banaya", entry.get("created_by_name") or entry.get("operator_name"), "text"), ("Kab", entry.get("created_at"), "datetime"),
           ("Checking", entry.get("checked_status"), "text"), ("Flag / reject ka reason", entry.get("flag_reason") or entry.get("rejection_reason"), "text")]
    return [{"label": label, "value": value, "kind": kind} for label, value, kind in out if value not in (None, "")]


async def detail(reader, user, module, entry_id):
    data = await reader.get(f"/api/checking/{module}/{entry_id}/detail")
    entry = next((v for v in data.values() if isinstance(v, dict) and v.get("id") == entry_id), None) if isinstance(data, dict) else None
    entry = entry or (data if isinstance(data, dict) and data.get("id") == entry_id else {})
    edits = (await reader.maybe(f"/api/checking/{module}/{entry_id}/changes") or {}).get("edits") or []
    lines = [{"item": ln.get("item_name") or ln.get("description"), "quantity": ln.get("quantity"), "unit": ln.get("unit"), "rate": ln.get("rate"),
              "amount": ln.get("total_amount") or ln.get("amount")} for ln in entry.get("line_items") or []]
    return {"module": module, "id": entry_id, "facts": facts(entry), "lines": lines, "edits": edits,
            "own": entry.get("created_by") == user["id"], "status": entry.get("checked_status"), "website": data,
            "photos": f"/checking/{module}/{entry_id}/photos"}


async def start(reader, module, entry_id, session_id):
    """Starts (or goes on with) the website's 30-second review clock for this person."""
    response = await reader.raw(f"/api/checking/{module}/{entry_id}/open", None, "POST", {"page_session_id": session_id})
    if response.status_code != 200:
        fail(response, (400, 404, 409))
    out = response.json()
    return {"remaining_seconds": out.get("remaining_seconds"), "min_review_seconds": out.get("min_review_seconds"), "opened_at": out.get("first_opened_at")}


async def decide(reader, module, entry_id, body, save_key):
    """Check / Flag / Reject in the website's own words; the same save key again = the same one decision."""
    if not save_key or not KEY.match(save_key):
        raise HTTPException(400, "Idempotency-Key header: one new key per decision, sent again unchanged on a retry")
    status = (body or {}).get("status")
    if status not in STATUSES:
        raise HTTPException(400, "status: checked, flagged ya rejected")
    payload = {"checked_status": status, "comment": str((body or {}).get("reason") or "").strip() or None,
               "checkbox_confirmed": bool((body or {}).get("confirmed")), "request_id": save_key}
    response = await reader.write("POST", f"/api/checking/{module}/{entry_id}/verify", payload, key=f"app:check:{save_key}")
    if response.status_code == 200:
        out = response.json()
        return {"ok": True, "status": out.get("checked_status"), "message": out.get("message")}
    if response.status_code in (401, 423) or response.status_code >= 500:
        fail(response)
    if response.status_code == 403:
        raise HTTPException(403, reason(response))
    return {"ok": False, "errors": [reason(response)], "wait": response.status_code == 429}
