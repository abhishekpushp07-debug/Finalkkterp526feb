"""As-of payout status, with opening arrears separate from actual payslips."""
from collections import defaultdict
from financial_report_common import complete, period_bounds, report
from access_control.salary_scope import salary_scope
from salary_report_ctc import month_cutoff
from staff_report_positions import staff_positions
from rejected_rule import counting
from supplier_settlement import money


async def salary_status_report(user, month=None, site_id=None, payment_status=None, date_to=None, staff_id=None):
    end, _ = period_bounds(None, month_cutoff(month, date_to))
    positions = await staff_positions(user, end, site_id)
    grouped = defaultdict(list)
    for row in positions["salary"]:
        grouped[row["source_id"]].append(row)
    slips = await complete("salary_slips", counting({"company_id": user["company_id"], **salary_scope(user, site_id),
        **({"month": month} if month else {}), **({"staff_id": {"$in": staff_id.split(",")}} if staff_id else {}), "$or": [
            {"financial_contract_version": 2, "salary_date": {"$lte": end}},
            {"financial_contract_version": {"$ne": 2}, "month": {"$lte": end[:7]}}]}))

    def item(source_id, rows, name, salary_month, source_type):
        entitlement = money(sum(r["entitlement_after_dated_recovery"] for r in rows)) if rows else None
        paid = money(sum(r["salary_cash_paid"] for r in rows)) if rows else None
        balance = money(entitlement - paid) if rows else None
        status = "unavailable" if balance is None else "paid" if balance <= 0 else "partial" if paid > 0 else "unpaid"
        return {"source_id": source_id, "source_type": source_type, "month": salary_month, "staff_name": name,
            "net_salary": entitlement, "paid": paid, "balance": balance, "status": status}

    data = [item(s["id"], grouped.get(s["id"], []), s.get("staff_name", ""), s["month"], "salary_slip") for s in slips]
    arrears = [item(key, values, values[0]["staff"], values[0]["date"][:7], "opening")
               for key, values in grouped.items() if values[0]["source_type"] == "opening"
               and (not staff_id or values[0]["staff_id"] in staff_id.split(","))]
    if payment_status:
        data = [r for r in data if r["status"] == payment_status]
        arrears = [r for r in arrears if r["status"] == payment_status]
    by_status = defaultdict(lambda: {"count": 0, "amount": 0})
    for row in data:
        by_status[row["status"]]["count"] += 1
        by_status[row["status"]]["amount"] = money(by_status[row["status"]]["amount"] + (row["net_salary"] or 0))
    tiles = {"total_slips": len(data), **{key: by_status[key]["count"] for key in ("paid", "partial", "unpaid")},
        "opening_arrears_count": len(arrears), "opening_arrears_due": money(sum(r["balance"] or 0 for r in arrears))}
    summary = {key: value for key, value in tiles.items() if key not in ("paid", "partial", "unpaid")}
    summary.update({key + "_count": tiles[key] for key in ("paid", "partial", "unpaid")})
    result = report("Salary Payment Status", None, end, summary,
        basis="Native salary cash and recoveries through the cutoff. Carry-forward arrears are liabilities, not newly earned payslips.",
        salary_slips=data, opening_arrears=arrears, missing_history=positions["missing_history"])
    return {**result, "tiles": tiles, "data": data, "by_status": [{"status": key, **value} for key, value in by_status.items()]}