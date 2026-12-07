"""Pehle / Baad sheet for the final guideline of 2026-11-26 (Pocket 0). Read-only: nothing on the live card changes."""
import io
from typing import Optional

import xlsxwriter
from fastapi import APIRouter, Depends
from fastapi.responses import Response

from deps import get_current_user
from rule_v26 import compute
from routers.site_trace import period

router = APIRouter(prefix="/api/simple-reports/company", tags=["Rule 2026-11-26"])
TABS = [("bill_value", "1 · Bill Value (sirf supplier: bill + bina-bill challan)"),
        ("advance_to_supplier", "2 · Advance to Supplier (sirf jaankari, kharcha nahi · owner 7 Dec)"),
        ("non_supplier_cost", "3 · Non-supplier payments"), ("other_cost", "4 · Other cost"), ("pc_cost", "5 · PC"),
        ("total_cost", "6 · Total expense excl suppl (3 + 4 + 5)"), ("transfer_kharcha", "7 · Site transfer kharcha (naya)"),
        ("total_expense", "8 · Total Expense (1 + 6 + 7)"), ("transfer_income", "Site transfer income (naya)"),
        ("transfer_net", "Transfer Net (purana box, ab nahi rahega)"), ("status_value", "Status")]
REASONS = [("other_bills_removed", "Contractor / baaki individuals ke bill Bill Value se hate (unka payment hi kharcha)"),
           ("supplier_challan_timing", "Supplier ka challan apni tareekh par gina (bill baaki, ya bill se pehle)"),
           ("supplier_advance", "Supplier advance kharche me (sirf jab 7 Dec ka niyam band ho)"),
           ("ex_bill_type_payments", "Contractor / baaki individuals ka payment ab kharche me"),
           ("wallet_to_staff", "Wallet Spend se staff ko seedha diya paisa ab kharche me"),
           ("transfer_kharcha", "Doosri site se aaya maal ab Total Expense me (Status par asar wahi)")]
NOTE = ("Koi entry badli nahi gayi. Yeh sirf dikhata hai ki naye niyam se card par kya aayega. Total Expense ka farq = "
        "neeche ki wajahon ka jod. Status ka farq = transfer chhod kar baaki wajahon ka jod (ulta); transfer se Status nahi badalta.")


async def build(user, date_from, date_to):
    df, dt = period(date_from, date_to)
    data = await compute(user, df, dt)
    for block in [data["company"], *data["sites"]] if data["company"] else []:
        block["tabs"] = [{"key": k, "tab": label, "old": block["old"][k], "new": block["new"][k],
                          "difference": round(block["new"][k] - block["old"][k], 2)} for k, label in TABS]
        block["reason_lines"] = [{"key": k, "reason": text, "amount": block["reasons"][k]} for k, text in REASONS if block["reasons"][k]]
        block["changed"] = any(t["difference"] for t in block["tabs"])
    return {"period": {"from": df, "to": dt}, **data, "note": NOTE,
            "changed_sites": sum(b["changed"] for b in data["sites"])}


@router.get("/rule-v26")
async def rule_v26(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await build(user, date_from, date_to)


def summary_sheet(wb, f, data):
    ws = wb.add_worksheet("Saar")
    ws.write(0, 0, "Naya kharcha niyam (26 Nov) · har site ka saar", f["title"])
    ws.write(1, 0, f"Period {data['period']['from']} to {data['period']['to']} · {NOTE}", f["muted"])
    ws.write_row(3, 0, ["Site", "Total Expense pehle", "Total Expense baad", "Farq", "Status pehle", "Status baad", "Farq"], f["head"])
    for r, b in enumerate([data["company"], *data["sites"]], 4):
        te, st = b["old"]["total_expense"], b["old"]["status_value"]
        ws.write(r, 0, b["site"], f["bold"] if b["site_id"] is None else None)
        for c, value in enumerate((te, b["new"]["total_expense"], b["new"]["total_expense"] - te,
                                   st, b["new"]["status_value"], b["new"]["status_value"] - st), 1):
            ws.write_number(r, c, round(value, 2), f["red"] if c in (3, 6) and round(value, 2) else f["rupee"])
    ws.set_column(0, 0, 40)
    ws.set_column(1, 6, 20)
    ws.freeze_panes(4, 1)


def detail_sheet(wb, f, data):
    ws = wb.add_worksheet("Pehle Baad")
    ws.write(0, 0, "Pehle / Baad — naya kharcha niyam (26 Nov guideline)", f["title"])
    ws.write(1, 0, f"Period {data['period']['from']} to {data['period']['to']}", f["muted"])
    r = 3
    for block in [data["company"], *data["sites"]]:
        ws.write(r, 0, block["site"], f["bold"])
        ws.write_row(r + 1, 0, ["Tab", "Pehle", "Baad", "Farq"], f["head"])
        r += 2
        for t in block["tabs"]:
            ws.write(r, 0, t["tab"])
            ws.write_number(r, 1, t["old"], f["rupee"])
            ws.write_number(r, 2, t["new"], f["rupee"])
            ws.write_number(r, 3, t["difference"], f["red"] if t["difference"] else f["rupee"])
            r += 1
        ws.write(r, 0, "Farq ki wajah" if block["reason_lines"] else "Koi farq nahi", f["muted"])
        r += 1
        for line in block["reason_lines"]:
            ws.write(r, 0, f"   {line['reason']}")
            ws.write_number(r, 3, line["amount"], f["rupee"])
            r += 1
        if block["unexplained_payments"]:
            ws.write(r, 0, "   Jaanch: Non-supplier payments ka yeh farq kisi wajah me nahi aaya", f["warn"])
            ws.write_number(r, 3, block["unexplained_payments"], f["red"])
            r += 1
        if block["pairs"]:
            ws.write_row(r, 0, ["   Site transfer jodi", "Aaya", "Gaya", "Net", "Kahan gina"], f["head"])
            r += 1
            for p in block["pairs"]:
                ws.write(r, 0, f"   {p['site']}")
                for c, key in enumerate(("received", "sent", "net"), 1):
                    ws.write_number(r, c, p[key], f["rupee"])
                ws.write(r, 4, p["counted_as"])
                r += 1
        r += 1
    ws.set_column(0, 0, 84)
    ws.set_column(1, 4, 18)


@router.get("/rule-v26/excel")
async def rule_v26_excel(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    data = await build(user, date_from, date_to)
    buffer = io.BytesIO()
    wb = xlsxwriter.Workbook(buffer, {"in_memory": True, "strings_to_numbers": False, "strings_to_formulas": False})
    f = {"head": wb.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#0F766E", "border": 1}),
         "rupee": wb.add_format({"num_format": "₹#,##,##0.00"}), "title": wb.add_format({"bold": True, "font_size": 14}),
         "muted": wb.add_format({"font_color": "#64748B"}), "bold": wb.add_format({"bold": True}),
         "warn": wb.add_format({"font_color": "#BE123C"}),
         "red": wb.add_format({"num_format": "₹#,##,##0.00", "bold": True, "font_color": "#BE123C"})}
    if data["company"]:
        summary_sheet(wb, f, data)
        detail_sheet(wb, f, data)
    else:
        wb.add_worksheet("Saar").write(0, 0, "Is period me koi site nahi")
    wb.close()
    return Response(buffer.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="Pehle_Baad_Naya_Niyam_{data["period"]["to"]}.xlsx"'})
