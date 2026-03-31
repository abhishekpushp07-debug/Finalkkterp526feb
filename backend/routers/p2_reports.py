"""
P2 Reports — 5 reports for commission deal tracking.
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timezone
from collections import defaultdict

from deps import db, get_current_user

router = APIRouter(prefix="/api/p2-reports", tags=["P2 Reports"])


def _parse(val):
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


async def _get_deals(cid, party_ids=None, status=None, date_from=None, date_to=None):
    q = {"company_id": cid, "status": {"$ne": "CANCELLED"}}
    if party_ids: q["counterparty_party_id"] = {"$in": party_ids}
    if status and status != "all": q["status"] = status
    if date_from: q["deal_date"] = {"$gte": date_from}
    if date_to: q.setdefault("deal_date", {})["$lte"] = date_to
    return await db.p2_deals.find(q, {"_id": 0}).sort("deal_date", -1).to_list(None)


@router.get("/deal-summary")
async def deal_summary(party_ids: Optional[str] = None, status: Optional[str] = None,
                       date_from: Optional[str] = None, date_to: Optional[str] = None,
                       user: dict = Depends(get_current_user)):
    deals = await _get_deals(user["company_id"], _parse(party_ids), status, date_from, date_to)
    total_bill = sum(d.get("bill_amount", 0) for d in deals)
    total_comm = sum(d.get("commission_amount", 0) for d in deals)
    total_net = sum(d.get("net_receivable_amount", 0) for d in deals)
    total_recv = sum(d.get("received_total", 0) for d in deals)
    total_pend = sum(d.get("pending_amount", 0) for d in deals)

    data = [{"deal_date": d.get("deal_date", ""), "party": d.get("counterparty_name", d.get("party_name", "")), "bill_amount": d.get("bill_amount", d.get("amount", 0)), "commission": d.get("commission_amount", 0), "net_receivable": d.get("net_receivable_amount", 0), "pending": d.get("pending_amount", 0)} for d in deals]
    return {
        "report_name": "P2 Deal Summary",
        "tiles": {"total_bill": total_bill, "total_commission": total_comm, "net_receivable": total_net, "received": total_recv, "pending": total_pend},
        "data": data,
    }


@router.get("/pending")
async def pending_deals(party_ids: Optional[str] = None, date_from: Optional[str] = None,
                        date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    deals = await _get_deals(user["company_id"], _parse(party_ids), "OPEN", date_from, date_to)
    open_deals = [d for d in deals if d.get("pending_amount", 0) > 0]
    total_pending = sum(d.get("pending_amount", 0) for d in open_deals)
    oldest = 0
    for d in open_deals:
        try:
            age = (datetime.now(timezone.utc) - datetime.strptime(d["deal_date"][:10], "%Y-%m-%d")).days
            oldest = max(oldest, age)
        except Exception:
            pass

    data = []
    for d in open_deals:
        try:
            age = (datetime.now(timezone.utc) - datetime.strptime(d["deal_date"][:10], "%Y-%m-%d")).days
        except Exception:
            age = 0
        data.append({"party": d.get("counterparty_name", d.get("party_name", "")), "deal_date": d.get("deal_date", ""), "net_receivable": d.get("net_receivable_amount", 0), "received": d.get("received_total", 0), "pending": d.get("pending_amount", 0), "age_days": age})
    data.sort(key=lambda x: x["pending"], reverse=True)

    return {
        "report_name": "P2 Pending (Outstanding)",
        "tiles": {"open_deals": len(open_deals), "total_pending": total_pending, "oldest_days": oldest},
        "data": data,
    }


@router.get("/receipts")
async def receipts_register(party_ids: Optional[str] = None, date_from: Optional[str] = None,
                            date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid}
    if date_from: q["receipt_date"] = {"$gte": date_from}
    if date_to: q.setdefault("receipt_date", {})["$lte"] = date_to
    receipts = await db.p2_receipts.find(q, {"_id": 0}).sort("receipt_date", -1).to_list(None)

    # Enrich with deal info
    deal_ids = list(set(r.get("p2_deal_id") for r in receipts))
    deals = {}
    if deal_ids:
        dl = await db.p2_deals.find({"id": {"$in": deal_ids}}, {"_id": 0, "id": 1, "deal_no": 1, "counterparty_name": 1}).to_list(None)
        deals = {d["id"]: d for d in dl}

    p_filter = _parse(party_ids)
    total = 0
    largest = 0
    data = []
    for r in receipts:
        deal = deals.get(r.get("p2_deal_id"), {})
        if p_filter and deal.get("counterparty_party_id") not in p_filter:
            continue
        amt = r.get("amount_received", 0)
        total += amt
        largest = max(largest, amt)
        data.append({"date": r["receipt_date"], "party": deal.get("counterparty_name", ""), "deal_ref": deal.get("deal_no", ""), "amount": amt, "mode": r.get("mode", ""), "bank": r.get("reference_no", "")})

    return {
        "report_name": "P2 Receipts Register",
        "tiles": {"total_received": total, "receipt_count": len(data), "largest_receipt": largest},
        "data": data,
    }


@router.get("/commission-cost")
async def commission_cost(party_ids: Optional[str] = None, date_from: Optional[str] = None,
                          date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    deals = await _get_deals(user["company_id"], _parse(party_ids), None, date_from, date_to)
    total_comm = sum(d.get("commission_amount", 0) for d in deals)

    # YTD
    fy_start = f"{datetime.now(timezone.utc).year}-04-01" if datetime.now(timezone.utc).month >= 4 else f"{datetime.now(timezone.utc).year - 1}-04-01"
    all_deals = await _get_deals(user["company_id"])
    ytd_deals = [d for d in all_deals if d.get("deal_date", "") >= fy_start]
    ytd_comm = sum(d.get("commission_amount", 0) for d in ytd_deals)

    total_bill = sum(d.get("bill_amount", d.get("amount", 0)) for d in deals)
    avg_rate = round(total_comm / total_bill * 100, 2) if total_bill else 0

    data = [{"deal_date": d.get("deal_date", ""), "party": d.get("counterparty_name", d.get("party_name", "")), "bill_amount": d.get("bill_amount", d.get("amount", 0)), "commission_pct": f"{d.get('commission_rate_or_amount', d.get('commission_pct', 0))}%" if d.get("commission_type") == "PERCENT" else "Flat", "commission_amount": d.get("commission_amount", 0), "status": d.get("status", "")} for d in deals]
    return {
        "report_name": "P2 Commission Cost",
        "tiles": {"commission_period": total_comm, "commission_ytd": ytd_comm, "avg_rate": f"{avg_rate}%"},
        "data": data,
    }


@router.get("/party-statement")
async def party_statement(party_id: Optional[str] = None, date_from: Optional[str] = None,
                          date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if not party_id:
        return {"report_name": "P2 Party Statement", "tiles": {}, "data": [], "note": "Select a party to view statement"}

    deals = await _get_deals(cid, [party_id], None, date_from, date_to)
    total_net = sum(d.get("net_receivable_amount", 0) for d in deals)
    total_recv = sum(d.get("received_total", 0) for d in deals)
    total_pend = sum(d.get("pending_amount", 0) for d in deals)

    # Build statement with deals and receipts interleaved
    data = []
    running_pending = 0
    for d in sorted(deals, key=lambda x: x["deal_date"]):
        running_pending += d.get("net_receivable_amount", 0)
        data.append({"date": d["deal_date"], "ref": d.get("deal_no", ""), "bill_amount": d["bill_amount"], "commission": d["commission_amount"], "net_receivable": d["net_receivable_amount"], "receipt": 0, "running_pending": running_pending})
        # Add receipts for this deal
        rcpts = await db.p2_receipts.find({"p2_deal_id": d["id"], "company_id": cid}, {"_id": 0}).sort("receipt_date", 1).to_list(500)
        for r in rcpts:
            running_pending -= r.get("amount_received", 0)
            data.append({"date": r["receipt_date"], "ref": r.get("receipt_no", "Receipt"), "bill_amount": 0, "commission": 0, "net_receivable": 0, "receipt": r["amount_received"], "running_pending": running_pending})

    return {
        "report_name": "P2 Party Statement",
        "tiles": {"net_receivable": total_net, "received": total_recv, "pending": total_pend},
        "data": data,
    }


@router.get("/catalog")
async def p2_report_catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 5, "section_name": "P2",
        "reports": [
            {"id": 1, "name": "P2 Deal Summary", "endpoint": "/deal-summary", "description": "All deals with bill, commission, pending"},
            {"id": 2, "name": "P2 Pending (Outstanding)", "endpoint": "/pending", "description": "Open deals with aging"},
            {"id": 3, "name": "P2 Receipts Register", "endpoint": "/receipts", "description": "All receipts received"},
            {"id": 4, "name": "P2 Commission Cost", "endpoint": "/commission-cost", "description": "Commission as expense, YTD and rates"},
            {"id": 5, "name": "P2 Party Statement", "endpoint": "/party-statement", "description": "Single party deal + receipt statement"},
        ]
    }
