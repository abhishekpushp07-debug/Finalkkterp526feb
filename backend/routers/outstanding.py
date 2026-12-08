"""
Outstanding Payables & Receivables Router — Universal, filterable, correct.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
from collections import defaultdict
import uuid

from deps import db, get_current_user, serialize_doc
from rejected_rule import counted, counting
from transaction_queries import site_scope

router = APIRouter(prefix="/api/outstanding", tags=["Outstanding"])


def _parse(val):
    if not val or val.strip() == "": return []
    return [v.strip() for v in val.split(",") if v.strip()]


async def _site_map(cid):
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    return {s["id"]: s["name"] for s in sites}


async def _party_map(cid):
    parties = await db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "party_type": 1, "phone": 1}).to_list(None)
    return {p["id"]: p for p in parties}


# ═══ OUTSTANDING PAYABLES (Universal) ═══

@router.get("/payables")
async def outstanding_payables(
    site_ids: Optional[str] = None,
    party_types: Optional[str] = None,
    party_ids: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Universal Outstanding Payables — Bills minus Payments, per party. Optimized with aggregation."""
    cid = user["company_id"]
    sites = site_scope(user, site_ids or None).get("site_id", {}).get("$in", [])   # a site-limited person: own sites only
    pt_filter = _parse(party_types)
    p_filter = _parse(party_ids)
    pm = await _party_map(cid)
    sm = await _site_map(cid)

    # Aggregate bills by party using pipeline
    bill_match = {"company_id": cid}
    if sites: bill_match["site_id"] = {"$in": sites}
    if pt_filter: bill_match["party_type"] = {"$in": pt_filter}
    if p_filter: bill_match["party_id"] = {"$in": p_filter}
    if date_from: bill_match["bill_date"] = {"$gte": date_from}
    if date_to: bill_match.setdefault("bill_date", {})["$lte"] = date_to
    if checked and checked != "all": bill_match["checked_status"] = checked

    bill_agg = await db.bills.aggregate([
        {"$match": counting(bill_match)},
        {"$group": {
            "_id": "$party_id",
            "total_billed": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
            "withheld": {"$sum": {"$ifNull": ["$withholding_amount", 0]}},
            "sites": {"$addToSet": "$site_id"},
            "oldest_date": {"$min": "$bill_date"},
        }}
    ]).to_list(None)

    billed = {b["_id"]: b for b in bill_agg if b["_id"]}

    # Aggregate payments by party
    pay_match = {"company_id": cid}
    if sites: pay_match["site_id"] = {"$in": sites}
    if p_filter: pay_match["party_id"] = {"$in": p_filter}
    if date_from: pay_match["payment_date"] = {"$gte": date_from}
    if date_to: pay_match.setdefault("payment_date", {})["$lte"] = date_to
    if checked and checked != "all": pay_match["checked_status"] = checked

    pay_agg = await db.payments.aggregate(counted([
        {"$match": pay_match},
        {"$group": {"_id": "$party_id", "total_paid": {"$sum": "$amount"}}}
    ])).to_list(None)

    paid = {p["_id"]: p["total_paid"] for p in pay_agg if p["_id"]}

    # Build results
    all_pids = set(list(billed.keys()) + list(paid.keys()))
    results = []
    for pid in all_pids:
        b_data = billed.get(pid, {})
        b = b_data.get("total_billed", 0)
        p = paid.get(pid, 0)
        pending = round(b - b_data.get("withheld", 0) - p, 2)
        if pending <= 0: continue
        party_info = pm.get(pid, {})
        ptype = party_info.get("party_type", "unknown")
        if pt_filter and ptype not in pt_filter: continue
        age_days = 0
        oldest = b_data.get("oldest_date", "")
        if oldest:
            try:
                od = datetime.strptime(oldest[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                age_days = (datetime.now(timezone.utc) - od).days
            except Exception: pass
        results.append({
            "party_id": pid,
            "party_name": party_info.get("name", "Unknown"),
            "party_type": ptype.replace("_", " ").title(),
            "phone": party_info.get("phone", ""),
            "sites": ", ".join(sm.get(s, s[:8]) for s in b_data.get("sites", [])),
            "total_billed": b,
            "total_paid": p,
            "withheld": b_data.get("withheld", 0),
            "pending": pending,
            "oldest_pending_days": age_days,
        })

    # ── BG CHARGES (unpaid bank guarantee charges) ──
    # Use aggregation to compute unpaid per BG in a single query
    bg_match = {"company_id": cid}
    if sites: bg_match["site_id"] = {"$in": sites}
    if date_from: bg_match["charge_date"] = {"$gte": date_from}
    if date_to: bg_match.setdefault("charge_date", {})["$lte"] = date_to

    bg_agg = await db.bg_charges.aggregate([
        {"$match": counting(bg_match)},
        {"$group": {
            "_id": "$bg_id",
            "total": {"$sum": "$total_amount"},
            "unpaid_total": {"$sum": {"$cond": [
                {"$or": [
                    {"$eq": ["$payment_reference", None]},
                    {"$eq": ["$payment_reference", ""]},
                    {"$not": {"$ifNull": ["$payment_reference", False]}}
                ]},
                "$total_amount", 0
            ]}},
            "site_id": {"$first": "$site_id"},
            "site_name": {"$first": "$site_name"},
            "bg_number": {"$first": "$bg_number"},
            "oldest": {"$min": "$charge_date"},
        }},
        {"$match": {"unpaid_total": {"$gt": 0}}}
    ]).to_list(None)

    if not pt_filter or "bg_charge" in pt_filter:
        for bg in bg_agg:
            age = 0
            if bg.get("oldest"):
                try:
                    age = (datetime.now(timezone.utc) - datetime.strptime(bg["oldest"][:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)).days
                except Exception: pass
            results.append({
                "party_id": f"bg_{bg['_id']}",
                "party_name": f"BG Charges - {bg['bg_number']}",
                "party_type": "BG Charge",
                "phone": "",
                "sites": bg.get("site_name", ""),
                "total_billed": bg["total"],
                "total_paid": bg["total"] - bg["unpaid_total"],
                "pending": bg["unpaid_total"],
                "oldest_pending_days": age,
                "source": "bg_charge",
            })

    results.sort(key=lambda x: x["pending"], reverse=True)
    total_pending = sum(r["pending"] for r in results)
    by_type = defaultdict(lambda: {"count": 0, "pending": 0})
    for r in results:
        by_type[r["party_type"]]["count"] += 1
        by_type[r["party_type"]]["pending"] += r["pending"]

    return {
        "report_name": "Outstanding Payables (Universal)",
        "summary": {"total_parties": len(results), "total_pending": total_pending},
        "by_type": [{"type": k, **v} for k, v in by_type.items()],
        "data": results,
    }


# ═══ OUTSTANDING RECEIVABLES (Universal) ═══

@router.get("/retention-due")
async def retention_due_reminder(site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Dashboard: Govt retention past its return date and not yet back (same rows as Outstanding Receivables)."""
    from govt_outstanding import retention_due
    return await retention_due(user, site_ids or None)


@router.get("/receivables")
async def outstanding_receivables(
    site_ids: Optional[str] = None,
    receivable_types: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Universal Outstanding Receivables — Expected minus Received."""
    cid = user["company_id"]
    sites = site_scope(user, site_ids or None).get("site_id", {}).get("$in", [])   # a site-limited person: own sites only
    type_filter = _parse(receivable_types)

    import asyncio as _aio
    # STEP 8 FIX: Parallel fetch of all data sources + lookups
    sm_t = _site_map(cid)
    pm_t = _party_map(cid)

    # Build queries for the party source (Govt comes from govt_outstanding)
    req = {"company_id": cid}
    if sites: req["site_id"] = {"$in": sites}
    if date_from: req["due_date"] = {"$gte": date_from}
    if date_to: req.setdefault("due_date", {})["$lte"] = date_to


    # Fetch all in parallel
    async def _empty(): return []
    async def _no_govt() -> tuple[list, None]: return [], None
    from govt_outstanding import govt_bills
    govt_t = govt_bills(user, site_ids or None, date_from, date_to) if (not type_filter or "government" in type_filter) else _no_govt()
    recv_t = db.receivable_entries.find(req, {"_id": 0}).to_list(None) if (not type_filter or any(t != "government" for t in type_filter)) else _empty()
    async def _p2():
        # Scoped Office deals, outstanding position today; never a site-limited user's hidden Office receivable.
        from p2_reporting import sources, deal_row, inside
        today = datetime.now(timezone.utc).date().isoformat()
        rows = []
        for d in (await sources(user, None, today))[0]:
            if inside(d.get("deal_date"), date_from, date_to or today) and (not sites or (d.get("office_site_id") or d.get("site_id")) in sites):
                rows.append({**d, **{k: v for k, v in deal_row(d, today).items() if k in ("received", "pending", "net_receivable")}})
        return rows
    p2_t = _p2() if (not type_filter or "p2" in type_filter) else _empty()

    sm, pm, (govt, govt_boxes), recv_entries, p2_deals = await _aio.gather(sm_t, pm_t, govt_t, recv_t, p2_t)
    results = []

    # A) Government Receivables: one row per site from the RA bill rows (govt_outstanding).
    by_site = defaultdict(lambda: {"expected": 0, "received": 0, "pending": 0, "retention_due": 0, "retention_deferred": 0, "count": 0, "oldest": ""})
    for b in govt:
        sid = b["site_id"] or "unknown"
        for k in ("expected", "received", "pending", "retention_due", "retention_deferred"):
            by_site[sid][k] += b[k]
        by_site[sid]["count"] += 1
        if b["pending"] > 0 and b["date"] and (not by_site[sid]["oldest"] or b["date"] < by_site[sid]["oldest"]):
            by_site[sid]["oldest"] = b["date"]
    for sid, data in by_site.items():
        if data["pending"] > 0.004:
            age = 0
            if data["oldest"]:
                try: age = (datetime.now(timezone.utc) - datetime.strptime(data["oldest"][:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)).days
                except Exception: pass
            results.append({
                "source": f"Govt - {sm.get(sid, 'Unknown')}",
                "type": "Government",
                "site": sm.get(sid, "Unknown"), "site_id": sid,
                "expected": round(data["expected"], 2),
                "received": round(data["received"], 2),
                "pending": round(data["pending"], 2),
                "retention_due": round(data["retention_due"], 2), "retention_deferred": round(data["retention_deferred"], 2),
                "entries": data["count"],
                "age_days": age,
            })

    # B) Party Receivables
    for e in recv_entries:
        ptype = (e.get("party_type") or "other").replace("_", " ").title()
        if type_filter and ptype.lower().replace(" ", "_") not in type_filter and "other" not in type_filter:
            continue
        pending = e.get("expected_amount", 0) - e.get("received_amount", 0)
        if pending <= 0: continue
        party_info = pm.get(e.get("party_id", ""), {})
        age = 0
        if e.get("due_date"):
            try: age = (datetime.now(timezone.utc) - datetime.strptime(e["due_date"][:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)).days
            except Exception: pass
        results.append({
            "source": party_info.get("name", e.get("description", "Unknown")),
            "type": ptype,
            "site": sm.get(e.get("site_id"), ""),
            "expected": e.get("expected_amount", 0),
            "received": e.get("received_amount", 0),
            "pending": pending,
            "due_date": e.get("due_date", ""),
            "category": e.get("category", ""),
            "age_days": age,
        })

    # C) P2 Receivables
    for d in p2_deals:
        pending = d["pending"] or 0
        if pending <= 0:
            continue
        age = 0
        if d.get("deal_date"):
            try: age = (datetime.now(timezone.utc) - datetime.strptime(d["deal_date"][:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)).days
            except Exception: pass
        results.append({
            "source": d.get("counterparty_name", "Unknown"),
            "type": "P2",
            "site": sm.get(d.get("office_site_id"), "Office"),
            "expected": d["net_receivable"],
            "received": d["received"],
            "pending": pending,
            "deal_no": d.get("deal_no", ""),
            "age_days": age,
        })

    results.sort(key=lambda x: x["pending"], reverse=True)
    total_pending = sum(r["pending"] for r in results)
    by_type = defaultdict(lambda: {"count": 0, "pending": 0})
    for r in results:
        by_type[r["type"]]["count"] += 1
        by_type[r["type"]]["pending"] += r["pending"]

    return {
        "report_name": "Outstanding Receivables (Universal)",
        "summary": {"total_entries": len(results), "total_pending": total_pending},
        "by_type": [{"type": k, **v} for k, v in by_type.items()],
        "data": results, "govt": {"boxes": govt_boxes, "bills": govt} if govt_boxes else None,
        "note": "Pending = Expected - Received. Govt pending = gross not yet certified + retention not yet back; TDS/GST/Other cuts are kharcha, not pending. Party receivables from receivable entries."
    }


# ═══ RECEIVABLE ENTRY CRUD ═══

class ReceivableEntryRequest(BaseModel):
    party_id: Optional[str] = None
    party_type: str = "other"
    site_id: Optional[str] = None
    expected_amount: float
    received_amount: float = 0
    due_date: Optional[str] = None
    category: str = ""
    description: str = ""
    remarks: Optional[str] = None

@router.get("/receivable-entries")
async def list_receivable_entries(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    q = {"company_id": user["company_id"], **site_scope(user, site_id or None)}
    entries = await db.receivable_entries.find(q, {"_id": 0}).sort("created_at", -1).to_list(500)
    pm = await _party_map(user["company_id"])
    sm = await _site_map(user["company_id"])
    for e in entries:
        e["party_name"] = pm.get(e.get("party_id", ""), {}).get("name", "")
        e["site_name"] = sm.get(e.get("site_id", ""), "")
        e["pending_amount"] = e.get("expected_amount", 0) - e.get("received_amount", 0)
    return {"entries": entries}

def _own_site(user: dict, site_id) -> None:
    """A site-limited person works only on his own sites, never on company-level (site-less) entries."""
    if site_id:
        site_scope(user, site_id)
    elif site_scope(user):
        raise HTTPException(status_code=403, detail="Pick one of your sites")


@router.post("/receivable-entries")
async def create_receivable_entry(request: ReceivableEntryRequest, user: dict = Depends(get_current_user)):
    _own_site(user, request.site_id)
    entry = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "party_id": request.party_id, "party_type": request.party_type,
        "site_id": request.site_id, "expected_amount": request.expected_amount,
        "received_amount": request.received_amount,
        "pending_amount": request.expected_amount - request.received_amount,
        "due_date": request.due_date, "category": request.category,
        "description": request.description, "remarks": request.remarks,
        "status": "open",
        "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.receivable_entries.insert_one(entry)
    return {"message": "Receivable entry created", "entry": serialize_doc(entry)}

@router.put("/receivable-entries/{entry_id}")
async def update_receivable_entry(entry_id: str, request: ReceivableEntryRequest, user: dict = Depends(get_current_user)):
    if request.received_amount > request.expected_amount:
        raise HTTPException(status_code=400, detail="Received cannot exceed expected")
    current = await db.receivable_entries.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0, "site_id": 1})
    if not current:
        raise HTTPException(status_code=404, detail="Entry not found")
    _own_site(user, current.get("site_id"))
    _own_site(user, request.site_id)
    pending = request.expected_amount - request.received_amount
    r = await db.receivable_entries.update_one(
        {"id": entry_id, "company_id": user["company_id"]},
        {"$set": {
            "party_id": request.party_id, "party_type": request.party_type,
            "site_id": request.site_id, "expected_amount": request.expected_amount,
            "received_amount": request.received_amount, "pending_amount": pending,
            "due_date": request.due_date, "category": request.category,
            "description": request.description, "remarks": request.remarks,
            "status": "closed" if pending <= 0 else "open",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if r.matched_count == 0: raise HTTPException(status_code=404, detail="Entry not found")
    return {"message": "Receivable entry updated"}
