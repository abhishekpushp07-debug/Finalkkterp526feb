"""Q17 / Q18 / F07 / F01: recognised revenue and the same exclusive cost population as the expense reports (E01), by original site.

RG = govt income by the owner's rule (gross − retention; retention / refund received later = income that day); OI = other income + actual FD interest; CN = every E01 cost family
except loan interest; CI = accrued loan interest. Gross = RG − CN; Net = RG + OI − CN − CI. Company-only / unallocated sources stay their own row.
Margins are recomputed from summed operands (never averaged); zero / negative revenue gives no margin.
"""
import asyncio
from collections import defaultdict

from expense_report_sources import FAMILY, expense_sources
from profit_rules import govt_income
from financial_report_common import complete, period_bounds, report, scoped
from supplier_settlement import money
from rejected_rule import counting
UNALLOCATED = "Company / unallocated"


def pct(part, whole):
    return round(part * 100 / whole, 2) if whole and whole > 0 else None


def operands(rows):
    rg = money(sum(r["amount"] for r in rows if r["kind"] == "rg"))
    oi = money(sum(r["amount"] for r in rows if r["kind"] == "oi"))
    cn = money(sum(r["amount"] for r in rows if r["kind"] == "cost" and r["family"] != "interest"))
    ci = money(sum(r["amount"] for r in rows if r["kind"] == "cost" and r["family"] == "interest"))
    ti = money(sum(r["amount"] for r in rows if r["kind"] == "ti"))   # site transfer income (sent more than received), not other income
    gross, net = money(rg + ti - cn), money(rg + oi + ti - cn - ci)
    return {"recognised_revenue": rg, "other_income": oi, "site_transfer_income": ti, "total_income": money(rg + oi + ti), "non_interest_cost": cn, "interest_cost": ci,
            "total_cost": money(cn + ci), "gross_profit": gross, "net_profit": net, "gross_margin_pct": pct(gross, rg), "net_margin_pct": pct(net, rg + oi)}


async def population(user, start=None, end=None, sites=None):
    end, _ = period_bounds(start, end)
    scope = scoped(user, sites)
    bounds = {"$lte": end, **({"$gte": start} if start else {})}
    cost, receipts, other, fd, site_docs = await asyncio.gather(
        expense_sources(user, start, end, sites), complete("govt_receipts", counting({**scope, "receipt_date": bounds})),
        complete("other_income", counting({**scope, "income_date": bounds, "auto_source": {"$ne": "fd_interest"}})), complete("fd_income", counting({**scope, "income_date": bounds})),
        complete("sites", {"company_id": user["company_id"]}, projection={"_id": 0, "id": 1, "name": 1}))
    names = {s["id"]: s["name"] for s in site_docs}
    rows = [{"kind": "cost", "family": r["family"], "site_id": r.get("site_id"), "date": r["date"], "amount": r["amount"]} for r in cost["rows"]]
    rows += [{"kind": "ti", "family": "site_transfer_income", "site_id": r["site_id"], "date": r["date"], "amount": r["amount"]} for r in cost["transfer_income"]]
    for g in receipts:  # owner rule: gross − retention; retention / refund received = income on its own date
        rows.append({"kind": "rg", "family": "revenue", "site_id": g.get("site_id"), "date": g["receipt_date"], "amount": govt_income(g)})
    rows += [{"kind": "oi", "family": "other_income", "site_id": o.get("site_id"), "date": o["income_date"], "amount": money(o.get("total_amount") or 0)} for o in other]
    rows += [{"kind": "oi", "family": "fd_interest", "site_id": f.get("site_id"), "date": f["income_date"], "amount": money(f.get("amount") or 0)} for f in fd]
    for r in rows:
        r["site"] = names.get(r["site_id"], UNALLOCATED) if r["site_id"] else UNALLOCATED
    return {"rows": rows, "missing": cost["missing"], "end": end, "cost_rows": cost["rows"]}


def by_site(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["site"], r["site_id"])].append(r)
    out = [{"site": k[0], "source_id": k[1], "source_type": None, **operands(v)} for k, v in groups.items()]
    return sorted(out, key=lambda r: (r["site"] == UNALLOCATED, -r["net_profit"]))


def families(rows, with_interest=True):
    groups = defaultdict(lambda: {"count": 0, "amount": 0.0})
    for r in rows:
        if r["kind"] == "cost" and (with_interest or r["family"] != "interest"):
            g = groups[r["family"]]
            g["count"] += 1
            g["amount"] = money(g["amount"] + r["amount"])
    return sorted(({"family": FAMILY.get(k, k), **v} for k, v in groups.items()), key=lambda r: -abs(r["amount"]))


def bridge(rows, s):
    out = [{"line": "Recognised govt revenue", "amount": s["recognised_revenue"], "kind": "income"},
           {"line": "Other income + FD interest", "amount": s["other_income"], "kind": "income"},
           *([{"line": "Site transfer income", "amount": s["site_transfer_income"], "kind": "income"}] if s["site_transfer_income"] else [])]
    out += [{"line": f["family"], "amount": -f["amount"], "kind": "cost"} for f in families(rows)]
    return out + [{"line": "Net profit", "amount": s["net_profit"], "kind": "result"}]


def finish(summary, missing):
    summary["missing_history_count"] = len(missing)
    summary["gross_margin"] = f"{summary['gross_margin_pct']:.2f}%" if summary["gross_margin_pct"] is not None else "No revenue"
    summary["net_margin"] = f"{summary['net_margin_pct']:.2f}%" if summary["net_margin_pct"] is not None else "No revenue"
    if missing:  # known amounts stay visible; profit is not certified
        summary["gross_profit"] = summary["net_profit"] = None
    return summary


BASIS = ("Owner's rule (2026-11-26): supplier challan is kharcha on its date and its bill adds only the difference; supplier advance is "
         "information only, never kharcha (owner 2026-12-07); for every other individual the payment is the kharcha (their bill / challan is a dues record). "
         "Site transfer per counterpart site: received more = kharcha, sent more = Site transfer income; transfers between the chosen sites cancel. "
         "Earned salary and accrued interest are kharcha, never what was paid. "
         "Advances count on the day given until adjusted against a bill / salary. Govt income = gross − retention; TDS / GST / other deducted are "
         "kharcha that day; retention or a refund is income on the day it comes. Also daily kharch, wallet spend, P2 commission, BG charges, FD loss. "
         "Loan / FD principal and wallet transfers are money movements, not cost. Company-only / unallocated items are their own row.")


async def gross_profit(user, start=None, end=None, sites=None):
    p = await population(user, start, end, sites)
    s = finish(operands(p["rows"]), p["missing"])
    keep = ("recognised_revenue", "non_interest_cost", "gross_profit", "gross_margin_pct", "gross_margin", "missing_history_count")
    return report("Gross Profit", start, p["end"], {k: s[k] for k in keep},
                  basis="Gross = recognised govt revenue − non-interest source cost (other income and loan interest are in Net Profit). " + BASIS,
                  by_site=by_site(p["rows"]), cost_families=families(p["rows"], with_interest=False))


async def net_profit(user, start=None, end=None, sites=None):
    p = await population(user, start, end, sites)
    s = finish(operands(p["rows"]), p["missing"])
    return report("Net Profit", start, p["end"], s, basis="Net = recognised revenue + other income − non-interest cost − accrued interest. " + BASIS,
                  bridge=bridge(p["rows"], s), by_site=by_site(p["rows"]), cost_families=families(p["rows"]))


async def profitability(user, start=None, end=None, sites=None):
    p = await population(user, start, end, sites)
    s = finish(operands(p["rows"]), p["missing"])
    months = defaultdict(list)
    for r in p["rows"]:
        months[r["date"][:7]].append(r)
    monthly = [{"month": k, **operands(v)} for k, v in sorted(months.items())]
    return report("Profitability Analysis", start, p["end"], s, basis="Per site and month: gross = RG − CN, net = RG + OI − CN − CI; margins from summed amounts. " + BASIS,
                  by_site=by_site(p["rows"]), monthly=monthly, cost_families=families(p["rows"]))


async def financial_summary(user, start=None, end=None, sites=None):
    from company_cash_report import cash_flow_statement
    from company_money_report import money_positions
    p, cash, positions = await asyncio.gather(population(user, start, end, sites), cash_flow_statement(user, start, end, sites),
                                              money_positions(user, start, p_end(start, end), sites))
    s = finish(operands(p["rows"]), p["missing"])
    c = cash["sections"]["summary"]
    summary = {**{k: s[k] for k in ("recognised_revenue", "other_income", "total_cost", "gross_profit", "net_profit", "net_margin")},
               "money_in": c["money_in"], "money_out": c["money_out"], "net_cash": money(c["money_in"] - c["money_out"]), "closing_liquid": c["closing_liquid"],
               **{r["key"]: r["amount"] for r in positions}, "missing_history_count": s["missing_history_count"]}
    return report("Financial Summary", start, p["end"], summary,
                  basis="Three separate blocks, never added together: profit (recognised revenue − source cost), actual money (bank + cash wallets) and "
                  "positions as of the end date (dues, loans, FD, BG). Net profit ≠ net cash; the cash-vs-cost bridge is in the Expense Cash vs Accrual report.",
                  profit_bridge=bridge(p["rows"], s), cash_statement=cash["sections"]["statement"], positions=positions, by_site=by_site(p["rows"]))


def p_end(start, end):
    return period_bounds(start, end)[0]
