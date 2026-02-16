"""
Outstanding Payables & Receivables Router — Universal, filterable, correct.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone
from collections import defaultdict
import uuid

from deps import db, get_current_user, require_permission, serialize_doc

router = APIRouter(prefix="/api/outstanding", tags=["Outstanding"])


def _parse(val):
    if not val or val.strip() == "": return []
    return [v.strip() for v in val.split(",") if v.strip()]


async def _site_map(cid):
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    return {s["id"]: s["name"] for s in sites}


async def _party_map(cid):
    parties = await db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "party_type": 1, "phone": 1}).to_list(5000)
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
    """Universal Outstanding Payables — Bills minus Payments, per party."""
    cid = user["company_id"]
    sites = _parse(site_ids)
    pt_filter = _parse(party_types)
    p_filter = _parse(party_ids)
    pm = await _party_map(cid)
    sm = await _site_map(cid)

    # Get ALL bills
    bq = {"company_id": cid}
    if sites: bq["site_id"] = {"$in": sites}
    if pt_filter: bq["party_type"] = {"$in": pt_filter}
    if p_filter: bq["party_id"] = {"$in": p_filter}
    if date_from: bq["bill_date"] = {"$gte": date_from}
    if date_to: bq.setdefault("bill_date", {})["$lte"] = date_to
    if checked and checked != "all": bq["checked_status"] = checked
    bills = await db.bills.find(bq, {"_id": 0, "party_id": 1, "party_type": 1, "site_id": 1, "grand_total": 1, "total_amount": 1, "bill_date": 1, "bill_no": 1}).to_list(10000)

    # Get ALL payments
    pq = {"company_id": cid}
    if sites: pq["site_id"] = {"$in": sites}
    if p_filter: pq["party_id"] = {"$in": p_filter}
    if date_from: pq["payment_date"] = {"$gte": date_from}
    if date_to: pq.setdefault("payment_date", {})["$lte"] = date_to
    if checked and checked != "all": pq["checked_status"] = checked
    payments = await db.payments.find(pq, {"_id": 0, "party_id": 1, "amount": 1, "party_type": 1}).to_list(10000)

    # Aggregate per party
    billed = defaultdict(float)
    paid = defaultdict(float)
    party_sites = defaultdict(set)
    oldest_bill_date = {}

    for b in bills:
        pid = b.get("party_id", "")
        if not pid: continue
        amt = b.get("grand_total", b.get("total_amount", 0))
        billed[pid] += amt
        if b.get("site_id"): party_sites[pid].add(b["site_id"])
        bd = b.get("bill_date", "")
        if bd and (pid not in oldest_bill_date or bd < oldest_bill_date[pid]):
            oldest_bill_date[pid] = bd

    for p in payments:
        pid = p.get("party_id", "")
        if not pid: continue
        # Filter by party_type if requested
        party_info = pm.get(pid, {})
        if pt_filter and party_info.get("party_type") not in pt_filter: continue
        paid[pid] += p.get("amount", 0)

    # Build results
    all_pids = set(list(billed.keys()) + list(paid.keys()))
    results = []
    for pid in all_pids:
        b = billed.get(pid, 0)
        p = paid.get(pid, 0)
        pending = b - p
        if pending <= 0: continue
        party_info = pm.get(pid, {})
        ptype = party_info.get("party_type", "unknown")
        if pt_filter and ptype not in pt_filter: continue
        # Calculate age
        age_days = 0
        if pid in oldest_bill_date:
            try:
                od = datetime.strptime(oldest_bill_date[pid][:10], "%Y-%m-%d")
                age_days = (datetime.now() - od).days
            except: pass
        results.append({
            "party_id": pid,
            "party_name": party_info.get("name", "Unknown"),
            "party_type": ptype.replace("_", " ").title(),
            "phone": party_info.get("phone", ""),
            "sites": ", ".join(sm.get(s, s[:8]) for s in party_sites.get(pid, set())),
            "total_billed": b,
            "total_paid": p,
            "pending": pending,
            "oldest_pending_days": age_days,
        })

    # ── BG CHARGES (unpaid bank guarantee charges) ──
    bgq = {"company_id": cid}
    if sites: bgq["site_id"] = {"$in": sites}
    if date_from: bgq["charge_date"] = {"$gte": date_from}
    if date_to: bgq.setdefault("charge_date", {})["$lte"] = date_to
    bg_charges = await db.bg_charges.find(bgq, {"_id": 0}).to_list(10000)

    # Group BG charges by BG (bg_id) - each BG is like a "party" for payables
    bg_charge_by_bg = defaultdict(lambda: {"total": 0, "charges": [], "site_id": "", "site_name": "", "bg_number": ""})
    for ch in bg_charges:
        bg_id = ch.get("bg_id", "")
        bg_charge_by_bg[bg_id]["total"] += ch.get("total_amount", 0)
        bg_charge_by_bg[bg_id]["site_id"] = ch.get("site_id", "")
        bg_charge_by_bg[bg_id]["site_name"] = ch.get("site_name", "")
        bg_charge_by_bg[bg_id]["bg_number"] = ch.get("bg_number", "")
        if not bg_charge_by_bg[bg_id].get("oldest") or ch.get("charge_date", "") < bg_charge_by_bg[bg_id]["oldest"]:
            bg_charge_by_bg[bg_id]["oldest"] = ch.get("charge_date", "")

    # Check which BG charges have been paid via payment_reference
    # BG charges without payment_reference are considered unpaid
    for bg_id, bg_data in bg_charge_by_bg.items():
        unpaid_charges = await db.bg_charges.find({
            "bg_id": bg_id, "company_id": cid,
            "$or": [{"payment_reference": None}, {"payment_reference": ""}, {"payment_reference": {"$exists": False}}]
        }, {"_id": 0, "total_amount": 1, "charge_date": 1}).to_list(500)
        unpaid_total = sum(c.get("total_amount", 0) for c in unpaid_charges)
        if unpaid_total <= 0:
            continue
        # Only include if not filtered by party_types or if 'bg_charge' is in filter
        if pt_filter and "bg_charge" not in pt_filter:
            continue
        age = 0
        if bg_data.get("oldest"):
            try:
                age = (datetime.now() - datetime.strptime(bg_data["oldest"][:10], "%Y-%m-%d")).days
            except: pass
        results.append({
            "party_id": f"bg_{bg_id}",
            "party_name": f"BG Charges - {bg_data['bg_number']}",
            "party_type": "BG Charge",
            "phone": "",
            "sites": bg_data["site_name"],
            "total_billed": bg_data["total"],
            "total_paid": bg_data["total"] - unpaid_total,
            "pending": unpaid_total,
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
    sites = _parse(site_ids)
    type_filter = _parse(receivable_types)
    sm = await _site_map(cid)
    pm = await _party_map(cid)
    results = []

    # A) Government Receivables
    if not type_filter or "government" in type_filter:
        gq = {"company_id": cid}
        if sites: gq["site_id"] = {"$in": sites}
        if date_from: gq["receipt_date"] = {"$gte": date_from}
        if date_to: gq.setdefault("receipt_date", {})["$lte"] = date_to
        receipts = await db.govt_receipts.find(gq, {"_id": 0}).to_list(10000)
        # Group by site for a cleaner view
        by_site = defaultdict(lambda: {"expected": 0, "received": 0, "pending": 0, "count": 0, "oldest": ""})
        for r in receipts:
            sid = r.get("site_id", "unknown")
            expected = r.get("expected_amount", r.get("gross_amount", 0))
            received = r.get("net_amount", 0)
            by_site[sid]["expected"] += expected
            by_site[sid]["received"] += received
            by_site[sid]["pending"] += expected - received
            by_site[sid]["count"] += 1
            rd = r.get("receipt_date", "")
            if rd and (not by_site[sid]["oldest"] or rd < by_site[sid]["oldest"]):
                by_site[sid]["oldest"] = rd
        for sid, data in by_site.items():
            if data["pending"] > 0:
                age = 0
                if data["oldest"]:
                    try: age = (datetime.now() - datetime.strptime(data["oldest"][:10], "%Y-%m-%d")).days
                    except: pass
                results.append({
                    "source": f"Govt - {sm.get(sid, 'Unknown')}",
                    "type": "Government",
                    "site": sm.get(sid, "Unknown"),
                    "expected": data["expected"],
                    "received": data["received"],
                    "pending": data["pending"],
                    "entries": data["count"],
                    "age_days": age,
                })

    # B) Party Receivables (from receivable_entries collection)
    if not type_filter or any(t != "government" for t in type_filter):
        req = {"company_id": cid}
        if sites: req["site_id"] = {"$in": sites}
        if date_from: req["due_date"] = {"$gte": date_from}
        if date_to: req.setdefault("due_date", {})["$lte"] = date_to
        entries = await db.receivable_entries.find(req, {"_id": 0}).to_list(10000)
        for e in entries:
            ptype = (e.get("party_type") or "other").replace("_", " ").title()
            if type_filter and ptype.lower().replace(" ", "_") not in type_filter and "other" not in type_filter:
                continue
            pending = e.get("expected_amount", 0) - e.get("received_amount", 0)
            if pending <= 0: continue
            party_info = pm.get(e.get("party_id", ""), {})
            age = 0
            if e.get("due_date"):
                try: age = (datetime.now() - datetime.strptime(e["due_date"][:10], "%Y-%m-%d")).days
                except: pass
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

    # C) P2 Receivables (commission deals net receivable)
    if not type_filter or "p2" in type_filter or not type_filter:
        p2q = {"company_id": cid, "status": {"$ne": "CANCELLED"}}
        if date_from: p2q["deal_date"] = {"$gte": date_from}
        if date_to: p2q.setdefault("deal_date", {})["$lte"] = date_to
        p2_deals = await db.p2_deals.find(p2q, {"_id": 0}).to_list(10000)
        for d in p2_deals:
            pending = d.get("pending_amount", 0)
            if pending <= 0:
                continue
            age = 0
            if d.get("deal_date"):
                try: age = (datetime.now() - datetime.strptime(d["deal_date"][:10], "%Y-%m-%d")).days
                except: pass
            results.append({
                "source": d.get("counterparty_name", "Unknown"),
                "type": "P2",
                "site": sm.get(d.get("office_site_id"), "Office"),
                "expected": d.get("net_receivable_amount", 0),
                "received": d.get("received_total", 0),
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
        "data": results,
        "note": "Pending = Expected - Received. Govt receivables from receipt records. Party receivables from receivable entries."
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
    q = {"company_id": user["company_id"]}
    if site_id: q["site_id"] = site_id
    entries = await db.receivable_entries.find(q, {"_id": 0}).sort("created_at", -1).to_list(500)
    pm = await _party_map(user["company_id"])
    sm = await _site_map(user["company_id"])
    for e in entries:
        e["party_name"] = pm.get(e.get("party_id", ""), {}).get("name", "")
        e["site_name"] = sm.get(e.get("site_id", ""), "")
        e["pending_amount"] = e.get("expected_amount", 0) - e.get("received_amount", 0)
    return {"entries": entries}

@router.post("/receivable-entries")
async def create_receivable_entry(request: ReceivableEntryRequest, user: dict = Depends(get_current_user)):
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
    if r.modified_count == 0: raise HTTPException(status_code=404, detail="Entry not found")
    return {"message": "Receivable entry updated"}
