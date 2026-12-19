"""E01–E09, F05, D05, L05: views over ONE exclusive dated cost population (expense_sources); cash stays a separate bridge."""
from collections import defaultdict
from fastapi import HTTPException
from financial_report_common import report
from supplier_settlement import money
from expense_report_sources import FAMILY, expense_sources
from profit_rules import staff_paid_rule
from expense_interest_rows import interest_paid_rule

NAMES = {"summary": "Total Expense Summary", "by-site": "Site-wise Comparison", "by-category": "Category Breakdown",
         "monthly-trend": "Monthly Trend", "cash-vs-accrual": "Cash vs Accrual Split", "top-expenses": "Top Expenses",
         "by-party": "Party-wise Expense", "checking-status": "Verification Status", "daily": "Daily Report",
         "analysis": "Expenses Analysis", "detailed": "Other Expenses", "register": "Expense Register"}
# Old filter values of the Detailed / Other Expenses screens -> family codes.
ALIASES = {"roznamcha": "wallet", "p2_commission": "commission", "loan_interest": "interest", "bg": "bg_charges", "bills": "supplier_bills"}
NOTES = {"supplier_bills": "Supplier challan is cost on its date, its bill adds only the difference; cash when paid. Gap = change in dues, retention, TDS.",
         "supplier_advance": "Paid to a supplier beyond bill + un-billed challan: information only since 2026-12-07, never cost.",
         "site_transfer": "Material received from a site outside the selection beyond what was sent back; no cash moves.",
         "payments": "Payments to any individual except a supplier (bank, cash or wallet) are cost when paid; their bills are dues records.", "daily_kharch": "Same entry is cost and cash.",
         "salary": ("Salary paid + Salary TDS deposited (owner 2026-12-07); earned salary is only the staff's baaki." if staff_paid_rule()
                    else "Earned on slip date; paid later. Gap = change in salary payable / overpaid."),
         "advance": ("Staff advance is cost on the day given, a refund is minus on its day; the part cut from salary is already less in the salary paid. A supplier advance is never cost."
                     if staff_paid_rule() else "Staff advance given and not yet adjusted is cost on the day given; once adjusted, the salary counts instead. A supplier advance is never cost."),
         "wallet": "Category kharch spent from a cash wallet (money given to a party from a wallet is a payment, not counted here).",
         "pc": "PC entries of the site (total only); no wallet or bank is debited by a PC entry.",
         "commission": "Withheld from the P2 collection; no cash paid.", "bg_charges": "Charge cost vs bank debit (bank debit includes GST).",
         "government": "Deducted from the govt receipt; no cash paid.", "fd_loss": "FD principal lost; no cash paid.",
         "interest": ("Byaaj diya = kharcha and cash on the same day (Pocket 5)." if interest_paid_rule() else "Earned interest vs interest paid. Gap = change in interest unpaid / prepaid.")}
BASIS = ("Owner's rule (2026-12-07): supplier challan on its date + bill difference, payments to every other individual (Payment + TDS in full), "
         "salary paid + Salary TDS deposited, " + ("interest paid (byaaj diya), " if interest_paid_rule() else "accrued interest, ") + "daily kharch, wallet category kharch, PC, P2 commission, BG charges, govt deductions (TDS / GST / other on the receipt date), "
         "FD loss, staff advance given (refund minus), and site-transfer kharcha from sites outside the selection. Supplier payments, contractor bills, earned salary, "
         "loan / FD principal and wallet transfers are not cost; a supplier advance is information only. "
         "Minus rows = reversals / corrections; known amounts only where history is incomplete.") if staff_paid_rule() else (
         "Owner's rule (2026-11-26): supplier challan on its date + bill difference, payments to every other individual, "
         "earned salary, accrued interest, daily kharch, wallet category kharch, PC, P2 commission, BG charges, govt deductions (TDS / GST / other on the receipt date), "
         "FD loss, staff advances not yet adjusted, and site-transfer kharcha from sites outside the selection. Supplier payments, contractor bills, salary payments, "
         "loan / FD principal and wallet transfers are not cost; a supplier advance is information only (owner 2026-12-07). "
         "Minus rows = reversals / corrections; known amounts only where history is incomplete.")


def totals(rows):
    result = dict.fromkeys(FAMILY, 0.0)
    for row in rows:
        result[row["family"]] = result.get(row["family"], 0.0) + row["amount"]
    return {**{k: money(v) for k, v in result.items()}, "total": money(sum(r["amount"] for r in rows)), "count": len(rows)}


def families(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["family"]].append(r)
    order = list(FAMILY)
    return [{"family": k, "family_label": FAMILY.get(k, k), "count": len(v), "amount": money(sum(r["amount"] for r in v)),
             "corrections": money(sum(r["amount"] for r in v if r["amount"] < 0))}
            for k, v in sorted(groups.items(), key=lambda kv: order.index(kv[0]) if kv[0] in order else len(order))]


def grouped(rows, key, name):
    groups = defaultdict(list)
    for r in rows:
        groups[r.get(key)].append(r)
    out = [{key: k, name: v[0].get(name) or "Unallocated", **totals(v)} for k, v in groups.items()]
    return sorted(out, key=lambda r: -abs(r["total"]))


def select(source, filters):
    rows = source["rows"]
    wanted = {ALIASES.get(t, t) for t in (filters.get("expense_types") or "").split(",") if t}
    if wanted:
        rows = [r for r in rows if r["family"] in wanted]
    categories = set(filter(None, (filters.get("categories") or "").split(",")))
    if categories:
        rows = [r for r in rows if r["category"] in categories or r["family"] in categories]
    status = filters.get("checked_status") or filters.get("checked")
    if status and status != "all":
        rows = [r for r in rows if r.get("checked_status", "unchecked") == status]
    if filters.get("party_id"):
        rows = [r for r in rows if r.get("party_id") == filters["party_id"]]
    for name, compare in (("amount_min", lambda a, b: a >= b), ("amount_max", lambda a, b: a <= b)):
        if filters.get(name) is not None:
            rows = [r for r in rows if compare(r["amount"], filters[name])]
    if filters.get("keyword"):
        word = filters["keyword"].casefold()
        rows = [r for r in rows if word in " ".join(str(r.get(k, "")) for k in ("ref", "category", "party", "site", "family")).casefold()]
    return sorted(rows, key=lambda r: (r["date"], r["family"], str(r.get("ref") or "")))


async def cash_bridge(user, filters, rows):
    """E05: recognised cost vs actual money out (bank books + cash wallets) by family; non-cost money out listed separately."""
    from company_cash_report import custody
    c = await custody(user, filters.get("date_from"), filters.get("date_to"), filters.get("sites"))
    out = [r for r in c["lines"] if r["direction"] == "out" and not r.get("internal")]
    cost, cash = defaultdict(float), defaultdict(float)
    for r in rows:
        cost[r["family"]] += r["amount"]
    for r in out:
        if r["family"]:
            cash[r["family"]] += r["amount"]
    bridge = [{"family": f, "family_label": label, "cost": money(cost[f]), "cash": money(cash[f]), "difference": money(cost[f] - cash[f]), "note": NOTES[f]}
              for f, label in FAMILY.items() if money(cost[f]) or money(cash[f])]
    other = defaultdict(lambda: {"count": 0, "amount": 0.0})
    for r in out:
        if not r["family"]:
            g = other[r["purpose"]]
            g["count"] += 1
            g["amount"] = money(g["amount"] + r["amount"])
    not_cost = sorted(({"purpose": k, **v} for k, v in other.items()), key=lambda r: -abs(r["amount"]))
    for r in out:
        r["family_label"] = FAMILY.get(r["family"], "Not a cost")
    cash_total = money(sum(r["amount"] for r in out))
    cash_cost = money(sum(r["cash"] for r in bridge))
    summary = {"cash_for_costs": cash_cost, "cost_minus_cash": money(sum(r["difference"] for r in bridge)),
               "cash_not_cost": money(cash_total - cash_cost), "total_money_out": cash_total,
               "noncash_cost": money(sum(cost[f] for f in ("commission", "government", "fd_loss")))}
    return summary, {"family_bridge": bridge, "cash_not_cost": not_cost, "cash_lines": out}, c["scope"]


async def expense_view(view, user, filters):
    source = await expense_sources(user, filters.get("date_from"), filters.get("date_to"), filters.get("sites"), view == "daily")
    rows = select(source, filters)
    info = select({"rows": source["supplier_advance_info"]}, {**filters, "expense_types": None}) if view == "summary" else []   # shown apart, never in the total
    for r in rows + info:
        r["family_label"] = FAMILY.get(r["family"], r["family"])
        r["entry"] = "reversal" if r["amount"] < 0 else "cost"
    values = totals(rows)
    summary = {"total_expense": values["total"], **{f: values.get(f, 0.0) for f in FAMILY}, "entry_count": len(rows),
               "correction_amount": money(sum(r["amount"] for r in rows if r["amount"] < 0)),
               "known_source_cost": values["total"], "missing_history_count": len(source["missing"]),
               "checked_amount": money(sum(r["amount"] for r in rows if r.get("checked_status") == "checked")),
               "unchecked_amount": money(sum(r["amount"] for r in rows if r.get("checked_status") != "checked")), "supplier_advance_info": money(sum(r["amount"] for r in info)),
               "supplier_advance_old": money(sum(r["amount"] for r in info if r["age_days"] >= 30))}
    summary["total_expense"] = None if source["missing"] else summary["total_expense"]
    site_data = [{"site_id": r["site_id"], "site": r["site"], **{k: v for k, v in r.items() if k not in ("site_id", "site")}}
                 for r in grouped(rows, "site_id", "site")]
    sections = {"by_family": families(rows), "by_site": site_data, "sources": rows, "missing_history": source["missing"], **({"supplier_advance_info": info} if view == "summary" else {})}
    basis = BASIS
    if view == "by-category":
        sections["by_category"] = [{"category": k, "family_label": FAMILY.get(v[0]["family"], ""), "count": len(v), "amount": money(sum(r["amount"] for r in v))}
                                   for k, v in sorted(_group(rows, "category").items(), key=lambda kv: -abs(sum(r["amount"] for r in kv[1])))]
    elif view == "by-party":
        sections["by_party"] = grouped(rows, "party_id", "party")
        summary["party_count"] = sum(1 for r in sections["by_party"] if r["party_id"])
        summary["unlinked_amount"] = money(sum(r["total"] for r in sections["by_party"] if not r["party_id"]))
    elif view in ("daily", "monthly-trend", "analysis"):
        key = "month" if view != "daily" else "date"
        sections["monthly" if key == "month" else "daily"] = [{key: k, **totals(v)} for k, v in sorted(_group(rows, "date", 7 if key == "month" else 10).items())]
        basis += " Monthly costs (salary, interest) sit on their period date, never spread evenly per day." if view == "daily" else ""
    elif view == "top-expenses":
        limit = filters.get("limit", 30)
        if not 1 <= limit <= 1000:
            raise HTTPException(422, "Limit must be between 1 and 1000")
        top = sorted(rows, key=lambda r: abs(r["amount"]), reverse=True)[:limit]
        sections["top_expenses"] = top
        summary.update(top_amount=money(sum(r["amount"] for r in top)), remaining_amount=money(values["total"] - sum(r["amount"] for r in top)),
                       shown_count=len(top))
    elif view == "checking-status":
        sections["by_status"] = [{"checked_status": k, "count": len(v), "amount": money(sum(r["amount"] for r in v))}
                                 for k, v in sorted(_group(rows, "checked_status").items())]
        summary.update(total_checked=summary["checked_amount"], total_unchecked=summary["unchecked_amount"],
                       rejected_amount=money(sum(r["amount"] for r in rows if r.get("checked_status") == "rejected")))
    elif view == "cash-vs-accrual":
        extra, tables, scope = await cash_bridge(user, filters, rows)
        summary.update(extra)
        sections.update(tables)
        basis = ("Cost (accrual) vs actual money out of bank books and cash wallets, family by family. " + scope +
                 "Money out that is not cost (loan principal, FD) is listed separately. Cost filters do not filter the cash side.")
    if view == "analysis":
        sections["top_expenses"] = sorted(rows, key=lambda r: abs(r["amount"]), reverse=True)[:10]
    result = report(NAMES[view], source["start"], source["end"], summary, basis=basis, **sections,
                    filters_applied={k: v for k, v in filters.items() if v not in (None, "")})
    # Stable compatibility keys for older readers (E02 by_site / total).
    return {**result, "summary": summary, "by_site": site_data, "total": values["total"]}


def _group(rows, key, width=None):
    out = defaultdict(list)
    for r in rows:
        value = r.get(key) or "unchecked" if key == "checked_status" else r.get(key)
        out[value[:width] if width and value else value].append(r)
    return out
