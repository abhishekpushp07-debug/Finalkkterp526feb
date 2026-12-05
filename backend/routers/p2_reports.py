"""Five independently defined P2 reports, derived from dated native sources."""
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from typing import Optional

from deps import get_current_user
from supplier_settlement import money
from rejected_rule import counts
from p2_reporting import (period, inside, sources, position, deal_row,
    commission_rows, receipt_rows, statement_events)

router = APIRouter(prefix="/api/p2-reports", tags=["P2 Reports"])


class ReportResult(BaseModel):
    model_config = ConfigDict(extra="allow")
    report_name: str
    tiles: dict
    data: list


def parties(value):
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def report(name, tiles, data, start, end, basis, **extra):
    return {"report_name": name, "tiles": tiles, "data": data,
        "period": {"from": start, "to": end}, "basis": basis, "rows_complete": True,
        "evidence_status": "Supporting commercial evidence pending; financial settlement is separate.", **extra}


@router.get("/deal-summary", response_model=ReportResult)
async def deal_summary(party_ids: Optional[str] = None, status: Optional[str] = None,
                       date_from: Optional[str] = None, date_to: Optional[str] = None,
                       user: dict = Depends(get_current_user)):
    start, end = period(date_from, date_to)
    deals, _ = await sources(user, parties(party_ids), end)
    rows = [deal_row(d, end) for d in deals if inside(d.get("deal_date"), start, end)]
    if status and status != "all":
        if status.upper() not in {"OPEN", "CLOSED", "CANCELLED", "UNRESOLVED", "REJECTED"}:
            raise HTTPException(400, "Unknown P2 financial status")
        rows = [row for row in rows if row["status"] == status.upper()]
    rows.sort(key=lambda row: (row["deal_date"], row["id"]), reverse=True)
    tiles = {"total_deals": len(rows), **{key: money(sum(row.get(field) or 0 for row in rows))
        for key, field in [("total_bill", "bill_amount"), ("total_commission", "commission"),
            ("net_receivable", "net_receivable"), ("received", "received"), ("pending", "pending")]}}
    return report("P2 Deal Summary", tiles, rows, start, end,
        "Deal-origin cohort; collections and financial position through closing cutoff, including now-closed deals.",
        incomplete_position_count=sum(row["pending"] is None for row in rows))


@router.get("/pending", response_model=ReportResult)
async def pending_deals(party_ids: Optional[str] = None, date_from: Optional[str] = None,
                        date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    start, end = period(date_from, date_to)
    deals, _ = await sources(user, parties(party_ids), end)
    rows = []
    for deal in deals:
        row = deal_row(deal, end)
        if row["pending"] is None or row["pending"] > 0 or row["excess_collection"]:
            row["age_days"] = (date.fromisoformat(end) - date.fromisoformat(deal["deal_date"])).days
            row["opening_pending"] = position(deal, start, before=True)["pending"] if start else 0
            rows.append(row)
    events = statement_events(deals)
    opening = money(sum(e["net_receivable"] - e["receipt"] for e in events if start and e["date"] < start))
    movements = [e for e in events if inside(e["date"], start, end)]
    new_entitlement = money(sum(e["net_receivable"] for e in movements if e["net_receivable"] > 0))
    adjustments = money(sum(e["net_receivable"] for e in movements if e["net_receivable"] < 0))
    received = money(sum(e["receipt"] for e in movements))
    rows.sort(key=lambda row: (-(row["pending"] or 0), row["id"]))
    return report("P2 Pending (Outstanding)", {"open_deals": sum((r["pending"] or 0) > 0 for r in rows),
        "total_pending": money(sum(r["pending"] or 0 for r in rows)),
        "excess_collection": money(sum(r["excess_collection"] or 0 for r in rows)),
        "oldest_days": max((r["age_days"] for r in rows), default=0)}, rows, start, end,
        "All entitlements originated by cutoff; opening is not restricted to the selected origin month. Age is since deal origin, not contractual overdue days.",
        period_bridge={"opening_signed_position": opening, "new_entitlement": new_entitlement,
            "entitlement_adjustments": adjustments, "actual_collections": received,
            "closing_signed_position": money(opening + new_entitlement + adjustments - received)},
        incomplete_position_count=sum(r["pending"] is None for r in rows))


@router.get("/receipts", response_model=ReportResult)
async def receipts_register(party_ids: Optional[str] = None, date_from: Optional[str] = None,
                            date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    start, end = period(date_from, date_to)
    deals, receipts = await sources(user, parties(party_ids), end)
    rows = await receipt_rows(user, deals, receipts, start, end)
    return report("P2 Receipts Register", {"total_received": money(sum(r["amount"] for r in rows)),
        "receipt_count": len(rows), "largest_receipt": max((r["amount"] for r in rows), default=0),
        **{f"{mode}_received": money(sum(r["amount"] for r in rows if r["mode"] == mode)) for mode in ("cash", "bank", "upi")}},
        rows, start, end, "Actual receipt-date activity; channel, receiving account/cash custody and reference are separate facts.",
        unresolved_custody_count=sum(r["custody_status"] == "unresolved" for r in rows))


@router.get("/commission-cost", response_model=ReportResult)
async def commission_cost(party_ids: Optional[str] = None, date_from: Optional[str] = None,
                          date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    start, end = period(date_from, date_to)
    deals, _ = await sources(user, parties(party_ids), end)
    rows = commission_rows(deals, start, end)
    cutoff = date.fromisoformat(end)
    fy_start = f"{cutoff.year if cutoff.month >= 4 else cutoff.year - 1}-04-01"
    ytd = commission_rows(deals, fy_start, end)
    origin = [d for d in deals if counts(d) and inside(d.get("deal_date"), start, end)]
    gross = money(sum(d.get("bill_amount", 0) for d in origin))
    weighted = money(sum(d.get("commission_amount", 0) for d in origin) / gross * 100) if gross > 0 else None
    return report("P2 Commission Cost", {"commission_period": money(sum(r["commission_amount"] for r in rows)),
        "commission_ytd": money(sum(r["commission_amount"] for r in ytd)), "origin_weighted_rate_pct": weighted},
        rows, start, end, "Dated Office commission originals and contras; zero cash effect. Weighted rate uses origin-cohort pricing, not net cancellation cost.",
        financial_year={"from": fy_start, "to": end, "basis": "Existing application April–March financial year"},
        unresolved_posting_count=sum(r["basis"].startswith("Unlinked") for r in rows))


@router.get("/party-statement", response_model=ReportResult)
async def party_statement(party_id: Optional[str] = None, date_from: Optional[str] = None,
                          date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    start, end = period(date_from, date_to)
    if not party_id:
        return report("P2 Party Statement", {}, [], start, end, "Select a party to view its statement.")
    deals, _ = await sources(user, [party_id], end)
    events = statement_events(deals)
    opening = money(sum(e["net_receivable"] - e["receipt"] for e in events if start and e["date"] < start))
    running, rows = opening, []
    for event in events:
        if not inside(event["date"], start, end):
            continue
        running = money(running + event["net_receivable"] - event["receipt"])
        rows.append({k: v for k, v in event.items() if k not in {"order", "created_at"}} | {"running_pending": running})
    positions = [position(d, end) for d in deals]
    return report("P2 Party Statement", {"opening_pending": opening,
        "net_receivable": money(sum(r["net_receivable"] for r in rows)),
        "received": money(sum(r["receipt"] for r in rows)),
        "closing_signed_position": running, "pending": money(sum(p["pending"] or 0 for p in positions)),
        "excess_collection": money(sum(p["excess"] or 0 for p in positions))}, rows, start, end,
        "All deal and actual-receipt events interleaved chronologically; period activity plus opening. Excess on one deal is not netted against another deal's receivable.",
        incomplete_position_count=sum(p["pending"] is None for p in positions))


@router.get("/catalog")
async def p2_report_catalog(user: dict = Depends(get_current_user)):
    names = [("P2 Deal Summary", "deal-summary", "Origin cohort and cutoff collections"),
        ("P2 Pending (Outstanding)", "pending", "Cutoff receivables and period bridge"),
        ("P2 Receipts Register", "receipts", "Actual channel, account, custody and reference"),
        ("P2 Commission Cost", "commission-cost", "Dated commission originals and contras"),
        ("P2 Party Statement", "party-statement", "Opening and chronological source movements")]
    return {"total_reports": 5, "section_name": "P2", "reports": [
        {"id": i, "name": name, "endpoint": f"/{slug}", "description": text}
        for i, (name, slug, text) in enumerate(names, 1)]}