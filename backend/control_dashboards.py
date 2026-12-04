"""O58 KPI Dashboard and O60 Operations Summary — the owner's control desk.

Money follows the owner's rule (same population as Q21 / F07 / Insights: bill raised, salary earned, advance until adjusted,
interest accrued; govt income = gross − retention). Checking / approvals / exceptions come from the Batch15 control reports."""
import asyncio
from collections import defaultdict

from company_profit_report import operands, population
from control_sources import by, control_rows, days, pending_at, status_counts, today_ist
from exception_reports import biggest, checker, duplicates, late, undone
from financial_report_common import complete, report, scoped
from supplier_settlement import money
from rejected_rule import counting

OWNER = ("Income / kharcha / profit by the owner's rule (same as Q21 and Insights): kharcha = bill raised, salary earned, advance until "
         "adjusted, interest accrued; govt income = gross − retention. Paid out / cash in are cash movements and never change profit. ")


def exceptions_of(rows):
    return late(rows) + duplicates(rows) + biggest(rows) + checker(rows) + undone(rows)


def money_lines(rows, pays, receipts, key):
    groups = defaultdict(lambda: {"p": [], "pay": 0.0, "cash": 0.0})
    for r in rows:
        groups[key(r)]["p"].append(r)
    for p in pays:
        groups[key({"date": p.get("payment_date"), "site_id": p.get("site_id")})]["pay"] += p.get("amount") or 0
    for g in receipts:
        groups[key({"date": g.get("receipt_date"), "site_id": g.get("site_id")})]["cash"] += g.get("net_amount") or 0
    return {k: {**{f: operands(v["p"])[f] for f in ("total_income", "total_cost", "net_profit", "net_margin_pct")},
                "paid_out": money(v["pay"]), "cash_in": money(v["cash"])} for k, v in groups.items()}


async def kpi_dashboard(user, start=None, end=None, site_ids=None):
    end = end or today_ist()
    scope, bounds = scoped(user, site_ids), {"$lte": end, **({"$gte": start} if start else {})}
    pop, rows, pays, receipts, sites = await asyncio.gather(
        population(user, start, end, site_ids), control_rows(user, start, end, site_ids),
        complete("payments", counting({**scope, "payment_date": bounds}), projection={"_id": 0, "payment_date": 1, "site_id": 1, "amount": 1}, limit=100000),
        complete("govt_receipts", counting({**scope, "receipt_date": bounds}), projection={"_id": 0, "receipt_date": 1, "site_id": 1, "net_amount": 1}, limit=100000),
        complete("sites", {"company_id": user["company_id"]}, projection={"_id": 0, "id": 1, "name": 1}))
    names = {s["id"]: s["name"] for s in sites}
    money_rows = pop["rows"]
    o, hits = operands(money_rows), exceptions_of(rows)
    c = status_counts(rows)
    by_month_money = money_lines(money_rows, pays, receipts, lambda r: (r.get("date") or "")[:7])
    checking_month = {m: status_counts(g) for m, g in _group(rows, lambda r: (r["date"] or "")[:7]).items()}
    months = sorted(set(by_month_money) | set(checking_month))
    monthly = [{"month": m, **by_month_money.get(m, {"total_income": 0.0, "total_cost": 0.0, "net_profit": 0.0, "net_margin_pct": None, "paid_out": 0.0, "cash_in": 0.0}),
                "entries": checking_month.get(m, {}).get("count", 0), "checked_pct": checking_month.get(m, {}).get("checked_pct")} for m in months if m]
    by_site_money = money_lines(money_rows, pays, receipts, lambda r: r.get("site_id"))
    checking_site = {k: status_counts(g) for k, g in _group(rows, lambda r: r["site_id"]).items()}
    site_rows = [{"site": names.get(k) or ("Company level" if not k else "Unknown site"), **v, "entries": checking_site.get(k, {}).get("count", 0),
                  "checked_pct": checking_site.get(k, {}).get("checked_pct"), "pending": checking_site.get(k, {}).get("unchecked", 0) + checking_site.get(k, {}).get("flagged", 0)}
                 for k, v in by_site_money.items()]
    site_rows.sort(key=lambda r: (r["site"] == "Company level", -r["net_profit"]))
    summary = {"net_profit": o["net_profit"], "total_income": o["total_income"], "total_cost": o["total_cost"], "net_margin_pct": o["net_margin_pct"],
               "gross_profit": o["gross_profit"], "paid_out": money(sum(p.get("amount") or 0 for p in pays)), "cash_in": money(sum(g.get("net_amount") or 0 for g in receipts)),
               "entry_count": c["count"], "checked_pct": c["checked_pct"], "pending_count": c["unchecked"] + c["flagged"], "rejected_count": c["rejected"],
               "exception_count": len(hits), "missing_history_count": len(pop["missing"])}
    return report("KPI Dashboard", start, end, summary, by_month=monthly, by_site=site_rows,
                  basis=OWNER + "Checking = entries dated in the period (Checking-screen entries + Roznamcha); exceptions = the Exception Report rules "
                  "except deletions.")


def _group(rows, key):
    out = defaultdict(list)
    for r in rows:
        out[key(r)].append(r)
    return out


async def operations_summary(user, start=None, end=None, site_ids=None):
    from approval_reports import approval_workflow
    end = end or today_ist()
    # "Every entry" is asked once and shared with the approvals part (it used to be read twice for the same answer).
    all_rows = asyncio.ensure_future(control_rows(user, None, None, site_ids))
    rows, everything, approvals = await asyncio.gather(control_rows(user, start, end, site_ids), all_rows,
                                                       approval_workflow(user, end, site_ids, all_rows))
    hits, waiting = exceptions_of(rows), [r for r in everything if pending_at(r, end)]
    for r in waiting:
        r["age"] = days(r["entered_on"], end) or 0
    old = [r for r in waiting if r["age"] > 30]
    oldest = lambda g: {"oldest_pending_days": max((r["age"] for r in waiting if r["site_id"] == g[0]["site_id"]), default=0)}  # noqa: E731
    a = approvals["sections"]["summary"]
    rules = defaultdict(int)
    for h in hits:
        rules[h["rule"]] += 1
    alerts = [(sev, area, text, n) for sev, area, text, n in (
        ("high", "Checking", "Entries waiting for checking for over 30 days", len(old)),
        ("high", "Checking", "Rejected entries waiting for the operator to correct", a["rejected_count"]),
        ("medium", "Checking", "Entries waiting for 2nd opinion", a["flagged_count"]),
        ("medium", "Purchase", f"Challans still to be billed (₹{a['to_bill_amount']:,.2f})", a["billing_count"]),
        ("medium", "Transfers", "Site / stock transfers waiting at a step", a["transfer_count"]),
        ("medium", "Masters", "Opening balances waiting to be verified", a["opening_count"]),
        ("high", "Exceptions", "Possible duplicate entries", rules["possible duplicate"]),
        ("medium", "Exceptions", "Entries made 7+ days after their date", rules["late entry"]),
        ("low", "Exceptions", "Cancelled / reversed entries", rules["reversal"] + rules["cancelled"]),
        ("high", "Users", "New users waiting for access", a["new_user_count"])) if n]
    c = status_counts(rows)
    summary = {"entry_count": c["count"], "total_amount": c["amount"], "checked_pct": c["checked_pct"], "pending_count": len(waiting),
               "pending_amount": money(sum(r["amount"] for r in waiting)), "over_30_count": len(old), "waiting_count": a["waiting_count"],
               "oldest_waiting_days": a["oldest_days"], "exception_count": len(hits), "rejected_count": a["rejected_count"], "to_bill_amount": a["to_bill_amount"],
               "alert_count": len(alerts)}
    return report("Operations Summary", start, end, summary,
                  alerts=[{"severity": s, "area": ar, "alert": t, "count": n} for s, ar, t, n in sorted(alerts, key=lambda x: ({"high": 0, "medium": 1, "low": 2}[x[0]], -x[3]))],
                  by_module=by(rows, "kind"), by_site=by(rows, "site_id", "site", oldest), approvals=approvals["sections"]["by_stage"],
                  exceptions=sorted(({"rule": k, "count": v} for k, v in rules.items()), key=lambda r: -r["count"]),
                  basis=("Entries made with a date inside the period, module by module (Checking-screen entries + Roznamcha). Waiting / "
                         f"approvals / pending checking are the position on {end}. Exceptions use the Exception Report rules (without deletions)."))
