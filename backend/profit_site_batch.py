"""Per-site profit for every site in one pass.

Same sources, filters, formulas and rounding as report_logic_canonical.oracle (canonical_snapshot) and
profit_engine.calculate_profit; each source is read once for all the sites and grouped by site, instead of the
whole oracle being run again for every site. tests/speed/parity_site_profit.py holds the two paths equal."""
import asyncio
from collections import defaultdict

from deps import db
from profit_rules import GOVT_INCOME_EXPR, GOVT_COST_EXPR, COST_MIRROR_MODULES, WALLET_SPEND, OWN_ENGINE_TYPES, pc_by_site
from report_logic_canonical.oracle import _dq
from rejected_rule import counting_for


def _q(company_id, site_ids, field, date_from, date_to, **extra):
    q = {"company_id": company_id, **extra, "site_id": {"$in": site_ids}}
    _dq(q, field, date_from, date_to)
    return q


async def _by_site(collection, match, sums, extra_key=None, before_group=()):
    """Totals per site. With extra_key the rows keep the oracle's own sub-groups, added up per site as the oracle adds them."""
    key = {"site": "$site_id", "sub": extra_key} if extra_key is not None else "$site_id"
    rows = await db[collection].aggregate([{"$match": counting_for(collection, match)}, *before_group, {"$group": {"_id": key, **sums}}]).to_list(None)
    out = defaultdict(lambda: {name: 0 for name in sums})
    for row in rows:
        site = row["_id"]["site"] if extra_key is not None else row["_id"]
        for name in sums:
            out[site][name] += row[name]
    return out


async def _gross_receipts(company_id, site_ids, date_from, date_to):
    rows = await db.govt_receipts.find(counting_for("govt_receipts", _q(company_id, site_ids, "receipt_date", date_from, date_to)),
                                       {"_id": 0, "site_id": 1, "gross_amount": 1}).to_list(None)
    out = defaultdict(int)
    for r in rows:
        out[r.get("site_id")] += r.get("gross_amount", 0)
    return out


def _roznamcha_dates(date_from, date_to):
    if not (date_from or date_to):
        return ()
    cond = {**({"$gte": date_from} if date_from else {}), **({"$lte": date_to} if date_to else {})}
    return ({"$addFields": {"_eff_date": {"$ifNull": ["$entry_date", "$expense_date"]}}}, {"$match": {"_eff_date": cond}})


async def site_profit_values(company_id, site_ids, date_from=None, date_to=None):
    """{site_id: the figures calculate_profit(site_ids=[site_id]) reports}, for all the sites at once."""
    site_ids = list(site_ids)
    if not site_ids:
        return {}
    from staff_financials import salary_cost_by_site
    from loan_interest_cost import accrued_loan_cost_by_site
    from p2_reconciliation import commission_cost_by_site
    total = {"total": {"$sum": "$amount"}}
    (receipts, gross, income, fd_income, bills, payments, kharch, salary, interest, bg, wallet, commission, fd_loss, pc) = await asyncio.gather(
        _by_site("govt_receipts", _q(company_id, site_ids, "receipt_date", date_from, date_to), {
            "net": {"$sum": {"$ifNull": ["$net_amount", 0]}}, "recognized": {"$sum": GOVT_INCOME_EXPR}, "classified": {"$sum": GOVT_COST_EXPR}}),
        _gross_receipts(company_id, site_ids, date_from, date_to),
        _by_site("other_income", _q(company_id, site_ids, "income_date", date_from, date_to), {"total": {"$sum": "$total_amount"}}),
        _by_site("fd_income", _q(company_id, site_ids, "income_date", date_from, date_to), total),
        _by_site("bills", _q(company_id, site_ids, "bill_date", date_from, date_to, bill_type={"$ne": "site_transfer_bill"}),
                 {"total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}, {"$ifNull": ["$bill_type", "other"]}),
        _by_site("payments", _q(company_id, site_ids, "payment_date", date_from, date_to, **{
            "party_type": {"$ne": "supplier"}, "source_module": {"$nin": COST_MIRROR_MODULES}, "cost_basis": {"$ne": "liability_settlement"},
            "$nor": [{"source_module": WALLET_SPEND, "party_type": {"$in": OWN_ENGINE_TYPES}}]}),
                 total, {"party_type": {"$ifNull": ["$party_type", "other"]}, "is_cash": {"$ifNull": ["$is_cash", False]}}),
        _by_site("expenses", _q(company_id, site_ids, "expense_date", date_from, date_to, expense_type={"$ne": "salary"}),
                 total, {"$ifNull": ["$category", "Other"]}),
        salary_cost_by_site(company_id, site_ids, date_from, date_to),
        accrued_loan_cost_by_site(company_id, site_ids, date_from, date_to),
        _by_site("bg_expenses", _q(company_id, site_ids, "expense_date", date_from, date_to), total),
        _by_site("roznamcha_expenses", _q(company_id, site_ids, None, None, None, party_id={"$in": [None, ""]}), total,
                 before_group=_roznamcha_dates(date_from, date_to)),
        commission_cost_by_site(company_id, site_ids, date_from, date_to),
        _by_site("fd_cash_movements", _q(company_id, site_ids, "movement_date", date_from, date_to), {"total": {"$sum": "$principal_loss"}}),
        pc_by_site(company_id, date_from, date_to, site_ids),
    )
    out = {}
    for sid in site_ids:
        net_rev = round(receipts[sid]["net"], 2)
        eff_rev = round(receipts[sid]["recognized"], 2)
        oi = round(income[sid]["total"] + fd_income[sid]["total"], 2)
        total_rev = round(eff_rev + oi, 2)
        bill_total = round(bills[sid]["total"], 2)
        nsup_cost = round(payments[sid]["total"], 2)
        dk = round(kharch[sid]["total"], 2)
        sal, intr, p2 = salary[sid], interest[sid], commission[sid]
        bg_total = round(bg[sid]["total"], 2)
        roz = round(wallet[sid]["total"], 2)
        ge = round(receipts[sid]["classified"], 2)
        loss = round(fd_loss[sid]["total"], 2)
        pc_total = round(pc.get(sid, {}).get("total", 0), 2)
        overhead = round(dk + sal + roz + p2 + bg_total + ge + loss + pc_total, 2)
        gross_profit = round(eff_rev - bill_total - nsup_cost - overhead, 2)
        net_profit = round(total_rev - bill_total - nsup_cost - overhead - intr, 2)
        other_expense = round(overhead + intr, 2)
        out[sid] = {
            "revenue": net_rev, "gross_receipts": gross[sid], "recognized_revenue": eff_rev, "other_income": oi, "total_revenue": total_rev,
            "supplier_bills": bill_total, "non_supplier_payments": nsup_cost, "daily_kharch": dk, "salary": sal, "roznamcha": roz,
            "p2_commission": p2, "interest_accrued": intr, "bg_charges": bg_total, "govt_expense": ge, "fd_principal_loss": loss, "pc": pc_total,
            "other_expense": other_expense, "total_expense": round(bill_total + nsup_cost + other_expense, 2),
            "direct_cost": bill_total, "overhead": overhead, "interest": intr,
            "gross_profit": gross_profit, "gross_margin_pct": round(gross_profit * 100 / net_rev, 1) if net_rev else 0,
            "net_profit": net_profit, "net_margin_pct": round(net_profit * 100 / total_rev, 1) if total_rev else 0,
        }
    from old_pl_kharcha import card_kharcha, old_pl_rule, with_card_kharcha
    if old_pl_rule(company_id):   # Kharcha Pocket 6: the card's kharcha, so this screen and the card show one number
        by_site, _ = await card_kharcha(company_id, date_from, date_to, site_ids)
        out = {sid: with_card_kharcha(values, by_site.get(sid, {})) for sid, values in out.items()}
    return out
