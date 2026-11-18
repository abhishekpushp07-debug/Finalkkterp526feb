"""Site card trace: every number on a Part-B site card (or the grand total) next to the sum of the source entries behind it,
the bridges that join them (Total cost, Total expense, Status), and a downloadable trace pack with one sheet per line."""
import asyncio
import io
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Optional

import xlsxwriter
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from deps import get_current_user
from supplier_settlement import money
from transaction_queries import site_scope

router = APIRouter(prefix="/api/simple-reports/company", tags=["Site Trace"])
LINES = [  # field, card key, label, group
    ("bill_value", "total_bill_value", "Bill Value", "cost"), ("non_supplier_cost", "non_supplier_cost", "Non-Supplier Payments", "cost"),
    ("other_cost", "other_cost", "Other Expense", "cost"), ("total_cost", "total_cost", "Total Cost", "cost"),
    ("total_expense", "total_expense", "Total Expense", "cost"), ("transfer_net", "transfer_net_effect", "Transfer Net", "transfer"),
    ("gross_received", "gross_received", "Gross Received", "income"), ("income_from_source", "income_from_source", "Income from Source", "income"),
    ("cheque_received", "cheque_received", "Cheque Received", "info"), ("retention_money", "retention_money", "Retention Money", "info"),
    ("retention_outstanding", "retention_outstanding", "Retention Outstanding", "info"),
]
GRAND_ONLY = [("p2_receivables", "p2_receivables", "P2 Receivables", "info"), ("bg_amount", "bg_amount", "BG Amount", "info"),
              ("interest_accrued", "total_interest_accrued", "Interest Accrued", "info")]


def period(date_from, date_to):
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    return date_from or f"{now.year if now.month >= 4 else now.year - 1}-04-01", date_to or now.strftime("%Y-%m-%d")


def bridge(label, left, parts):
    right = money(sum(v for _, v in parts))
    return {"label": label, "card_value": money(left), "parts": [{"label": k, "value": money(v)} for k, v in parts], "worked_out": right,
            "difference": money(left - right), "matches": not money(left - right)}


async def build_trace(user, site_id, date_from, date_to, with_rows=False):
    from routers.dashboard_widgets import compute_partb_site_table
    from routers.reports_simple import partb_drilldown
    site_scope(user, site_id)
    df, dt = period(date_from, date_to)
    sites, totals, _ = await compute_partb_site_table(company_id=user["company_id"], from_date=df, to_date=dt, site_ids=[site_id] if site_id else None, user=user)
    card = next((s for s in sites if s["site_id"] == site_id), None) if site_id else totals
    if card is None:
        raise HTTPException(404, "Site not found on the Current Status cards for this period")
    if not site_id and card.get("company_other_cost") is not None:
        card = {**card, "other_cost": card["company_other_cost"]}
    lines = LINES + ([] if site_id else GRAND_ONLY)
    gate = asyncio.Semaphore(4)

    async def one(field, key, label, group):
        async with gate:
            drill = await partb_drilldown(site_id=site_id, field=field, date_from=df, date_to=dt, user=user)
        meta = drill.get("meta", {})
        card_value = card.get(key)
        total = meta.get("total")
        diff = money((card_value or 0) - (total or 0)) if total is not None and card_value is not None else None
        line = {"field": field, "label": label, "group": group, "card_value": card_value, "entries_total": total, "entries": drill.get("count", 0),
                "difference": diff, "matches": diff == 0, "formula": meta.get("formula"), "missing_history": meta.get("missing_history_count") or 0}
        if with_rows:
            line["columns"] = [c for c in (meta.get("columns") or []) if c not in ("source_id", "source_type")]
            line["rows"] = drill.get("rows", [])
        return line
    out = await asyncio.gather(*(one(*spec) for spec in lines))
    tn = card.get("transfer_net_effect") or 0
    revenue = card.get("effective_revenue") or 0
    bridges = [bridge("Total Cost = Non-Supplier Payments + Other Expense", card.get("total_cost") or 0,
                      [("Non-Supplier Payments", card.get("non_supplier_cost") or 0), ("Other Expense", card.get("other_cost") or 0)]),
               bridge("Total Expense = Bill Value + Total Cost", card.get("total_expense") or 0,
                      [("Bill Value", card.get("total_bill_value") or 0), ("Total Cost", card.get("total_cost") or 0)]),
               bridge("Status = Recognised Govt Revenue + Other Income ± Transfer Net − Total Expense", card.get("status_value") or 0,
                      [("Recognised Govt Revenue", revenue), ("Other Income", card.get("income_from_source") or 0), ("Transfer Net", tn),
                       ("Total Expense", -(card.get("total_expense") or 0))])]
    return {"site": {"id": site_id, "name": card.get("site_name") if site_id else "All Sites · Grand Total"}, "period": {"from": df, "to": dt},
            "status_value": card.get("status_value"), "recognised_revenue": revenue, "lines": out, "bridges": bridges,
            "all_match": all(l["matches"] for l in out if l["difference"] is not None) and all(b["matches"] for b in bridges),
            "checked_at": datetime.now(timezone.utc).isoformat()}


@router.get("/site-trace")
async def site_trace(site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await build_trace(user, site_id, date_from, date_to)


def header(key):
    return " ".join(w.upper() if w in ("gst", "tds", "id", "p2", "bg") else w.capitalize() for w in key.split("_"))


@router.get("/site-trace/excel")
async def site_trace_excel(site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
                           user: dict = Depends(get_current_user)):
    trace = await build_trace(user, site_id, date_from, date_to, with_rows=True)
    buffer = io.BytesIO()
    wb = xlsxwriter.Workbook(buffer, {"in_memory": True, "strings_to_numbers": False, "strings_to_formulas": False})
    head = wb.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#0F766E", "border": 1})
    rupee = wb.add_format({"num_format": "₹#,##,##0.00"})
    bold_rupee = wb.add_format({"num_format": "₹#,##,##0.00", "bold": True, "bg_color": "#F0FDFA", "top": 1})
    ok, bad = wb.add_format({"bold": True, "font_color": "#047857"}), wb.add_format({"bold": True, "font_color": "#BE123C"})
    title, muted = wb.add_format({"bold": True, "font_size": 14}), wb.add_format({"font_color": "#64748B"})
    ws = wb.add_worksheet("Trace")
    ws.write(0, 0, f"Site card trace — {trace['site']['name']}", title)
    ws.write(1, 0, f"Period {trace['period']['from']} to {trace['period']['to']} · {'Every line matches its entries' if trace['all_match'] else 'Some lines differ — see red'}", muted)
    ws.write_row(3, 0, ["Line", "Card value", "Sum of entries", "Entries", "Difference", "Result", "How it is worked out"], head)
    for r, line in enumerate(trace["lines"], start=4):
        ws.write(r, 0, line["label"])
        for c, k in ((1, "card_value"), (2, "entries_total"), (4, "difference")):
            if line[k] is not None:
                ws.write_number(r, c, line[k], rupee)
        ws.write_number(r, 3, line["entries"])
        ws.write(r, 5, "Matches" if line["matches"] else "Differs", ok if line["matches"] else bad)
        ws.write(r, 6, line["formula"] or "")
    r = 5 + len(trace["lines"])
    for b in trace["bridges"]:
        r += 1
        ws.write(r, 0, b["label"], wb.add_format({"bold": True}))
        for part in b["parts"]:
            r += 1
            ws.write(r, 0, f"   {part['label']}")
            ws.write_number(r, 1, part["value"], rupee)
        r += 1
        ws.write(r, 0, "   Card value / worked out")
        ws.write_number(r, 1, b["card_value"], bold_rupee)
        ws.write_number(r, 2, b["worked_out"], bold_rupee)
        ws.write(r, 5, "Matches" if b["matches"] else f"Differs by {b['difference']}", ok if b["matches"] else bad)
    ws.set_column(0, 0, 44)
    ws.set_column(1, 5, 16)
    ws.set_column(6, 6, 80)
    for line in trace["lines"]:
        sheet = wb.add_worksheet(line["label"][:31])
        cols = line["columns"] or sorted({k for row in line["rows"] for k in row if not k.endswith("_id") and k != "id"})
        sheet.write_row(0, 0, [header(c) for c in cols], head)
        for ri, row in enumerate(line["rows"], start=1):
            for ci, c in enumerate(cols):
                v = row.get(c)
                if isinstance(v, bool):
                    sheet.write(ri, ci, "Yes" if v else "No")
                elif isinstance(v, (int, float)):
                    sheet.write_number(ri, ci, v, rupee if isinstance(v, float) else None)
                elif v is not None:
                    sheet.write_string(ri, ci, str(v))
        total_row = len(line["rows"]) + 1
        sheet.write(total_row, 0, "Total (card)", wb.add_format({"bold": True, "top": 1}))
        if line["entries_total"] is not None:
            sheet.write_number(total_row, 1, line["entries_total"], bold_rupee)
        sheet.set_column(0, max(len(cols) - 1, 0), 18)
        sheet.freeze_panes(1, 0)
    wb.close()
    name = "".join(ch if ch.isalnum() else "_" for ch in trace["site"]["name"])
    return Response(buffer.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="Site_Trace_{name}_{trace["period"]["to"]}.xlsx"'})
