"""Pocket 12 (owner 9 Dec): Business aur CA ka milaan. Read only: the business books (the Dashboard rule) next to the Tally file of the same
period and sites, and every rule reason the two differ, with its amount and count. Nothing is saved and no figure anywhere changes."""
from collections import defaultdict

from fastapi import HTTPException

from audit_book import need
from supplier_settlement import money

from .lens import apply, of_any
from .tally import Maker, is_held, paise

EXPENSE_GROUPS = {"Purchase Accounts", "Direct Expenses", "Indirect Expenses"}
INCOME_GROUPS = {"Sales Accounts", "Direct Incomes", "Indirect Incomes"}
PARTY = ("supplier", "subcontractor", "labour")
# key -> (label, business side, Tally side, "kharcha" / "income", sign of Business − Tally)
LINES = {
    "deposit_given": ("Jama / EMD diya", "Kharcha (us din)", "Deposit ledger (asset)", "kharcha", 1),
    "deposit_back": ("Jama / EMD wapas aaya", "Kharcha minus (us din)", "Deposit ledger kam", "kharcha", -1),
    "deposit_zabt": ("Jama / EMD zabt", "Koi badlaav nahi (kharcha pehle hi hua)", "'EMD / Security Forfeited' kharcha", "kharcha", -1),
    "te_back": ("Time Extension rok wapas mila", "Income (us din)", "'Time Extension Held' asset kam", "income", 1),
    "te_zabt": ("Time Extension rok zabt", "Koi badlaav nahi", "Penalty kharcha", "kharcha", -1),
    "retention_back": ("Retention wapas mila", "Income (us din)", "Retention asset kam", "income", 1),
    "salary_tds_cut": ("Salary TDS kata (In Audit salary payment ke din; payment ulti ho to ulta)", "Salary kharcha jab TDS jama ho", "Salary kharcha / TDS Payable", "kharcha", -1),
    "salary_tds_jama": ("Salary TDS jama kiya", "Salary kharcha (TDS jama)", "TDS Payable kam", "kharcha", 1),
    "salary_tds_outside": ("Salary TDS: payment Audit me nahi", "Salary kharcha (business me)", "Journal nahi bana (payment Tally file me nahi)", "kharcha", 0),
    "salary_tds_cash_part": ("Salary ki ek kist cash me (Audit ke bahar)", "Salary kharcha (business me)", "Tally me nahi; is slip ka TDS Journal bank kist par bana", "kharcha", 0),
    "tax_paid": ("Tax payment (Income Tax / GST)", "Kharcha 'Tax'", "Advance Tax / GST Cash (asset)", "kharcha", 1),
    "tax_refund": ("Tax refund (Income Tax / GST)", "Other income", "Advance Tax / GST Cash kam", "income", 1),
    "other_income_cash": ("Other Income (cash, Audit ke bahar)", "Income (business me)", "Tally me nahi (cash / bina bank, Audit ke bahar)", "income", 1),
    "govt_cut": ("Govt receipt se TDS / GST kata", "Kharcha (us din)", "TDS / GST Receivable (asset)", "kharcha", 1),
    "govt_income": ("Govt receipt income (gross − retention − Time Extension rok)", "Income", "Department ledger (RA bill / Sales CA khud daalta hai)", "income", 1),
    "deduction_back": ("TDS / GST katauti wapas mili", "Income (us din)", "Receivable kam", "income", 1),
    "other_back": ("Doosri katauti (cess / royalty / other) wapas mili", "Income (us din)", "Usi kharcha ledger me kam", "both", 1),
}
SALARY_LINES = ("salary_tds_cut", "salary_tds_jama")


class Match(Maker):
    """The Tally file of the period as if every In Audit section went in the file (no start date / books beginning / by-hand switch)."""

    def __init__(self, user, start, end, site_ids=None):
        super().__init__(user, start, end, site_ids)
        self.lines, self.opened = defaultdict(lambda: [0, 0.0]), False

    def add(self, head, row):
        if not self.opened:
            self.settings = {**self.settings, "start_date": None, "books_from": None, "sections": {k: True for k in self.settings["sections"]}}
            self.opened = True
        super().add(head, row)
        if self.outcome.get(self.vid(head, row)) == "voucher":
            for key, amount in self.reasons(head, self.tagged(head, row)):
                if paise(amount):
                    line = self.lines[key]
                    line[0], line[1] = line[0] + 1, line[1] + amount

    def reasons(self, head, row):
        a = row["amount"]
        if row.get("deposit_zabt"):
            return [("deposit_zabt", a)]
        if head in PARTY and row.get("purpose") == "deposit":
            return [("deposit_given", a)] if a > 0 else [("deposit_back", -a)]
        if row.get("tax_head"):
            return [("tax_paid" if head == "supplier" else "tax_refund", a)]
        if row.get("tds_cut"):
            return [("salary_tds_cut", a)]
        if head == "other_out" and str(row.get("kind") or "").startswith("Salary TDS"):
            return [("salary_tds_jama", a)]
        if head != "govt":
            return []
        if row.get("te_zabt"):
            return [("te_zabt", a)]
        doc = self.receipts.get(row["id"]) or {}
        if row["kind"] != "Receipt":
            part, source = doc.get("component"), self.receipts.get(row.get("source_id")) or {}
            if part == "time_extension" and not is_held(source):
                return []   # switch off: penalty money back, income on both sides
            if part in ("retention", "time_extension"):
                return [("retention_back" if part == "retention" else "te_back", a)]
            if part == "other":
                return [] if self.refund_part(source, doc.get("other_part")) == "penalty_refund" else [("other_back", a)]   # penalty money back: income on both sides
            return [("deduction_back", a)]
        held = (doc.get("time_extension_charge") or 0) if is_held(doc) else 0
        return [("govt_income", (row.get("gross") or 0) - (row.get("retention") or 0) - held), ("govt_cut", (row.get("tds") or 0) + (row.get("gst") or 0))]

    def totals(self):
        kharcha = income = 0
        for v in self.vouchers:
            for key, value in v["pairs"]:
                group = self.ledgers[key]["group"]
                kharcha += paise(value) if group in EXPENSE_GROUPS else 0
                income -= paise(value) if group in INCOME_GROUPS else 0
        return money(kharcha / 100), money(income / 100)


def business(data):
    kpis = {k.get("drilldown_type"): k for k in data["kpis"] if k.get("drilldown_type")}
    rows = kpis["profit_net"]["details"]["extra_sections"][0]["rows"]
    revenue = next((r["value"] for r in rows if str(r["label"]).strip() == "= Total Revenue"), None)
    return {"kharcha": money(kpis["cost_total_expense"]["value"]), "income": money(revenue or 0), "profit": money(kpis["profit_net"]["value"]),
            "salary_paid_rule": "Paid" in str(kpis.get("cost_salary", {}).get("label") or "")}


def limited(user):
    """R-BUG-170: a person who may see only some sites (site login or a site-limited CA link) gets only those sites' own figures."""
    return bool((of_any(user) or {}).get("site_ids")) or (bool(user.get("assigned_site_ids")) and not (user.get("is_owner") or user.get("is_admin")))


COMPANY_LEVEL = "Company-level kharcha (jo kisi site ka nahi, jaise bina site ki salary ya loan byaaj) is Milaan me nahi gina gaya"


def site_business(data, sites):
    rows = [r for r in data["site_table"] if r.get("site_id") in sites]
    fd = paise((data.get("profit_components") or {}).get("fd_loss"))   # R-BUG-186: these sites' own FD principal loss (read for these sites only)
    kharcha, profit = sum(paise(r.get("total_expense")) for r in rows) + fd, sum(paise(r.get("status_value")) for r in rows) - fd
    return {"kharcha": money(kharcha / 100), "income": money((kharcha + profit) / 100), "profit": money(profit / 100), "sites_only": True,
            "fd_loss": money(fd / 100), "company_level": COMPANY_LEVEL, "salary_paid_rule": business(data)["salary_paid_rule"]}


async def business_of(user, start, end, sites):
    from insights_drilldowns import _insights
    if not limited(user):
        return business(await _insights(user, start, end, sites))
    if not sites:
        raise HTTPException(403, "No site is shared with you")
    return site_business(await _insights({**user, "assigned_site_ids": []}, start, end, sites), set(sites))


async def build(user, start, end, site_ids=None):
    need(user, "view")
    start, end, site_ids = apply(of_any(user), start, end, site_ids)   # same scope however it is called
    match = await Match(user, start, end, site_ids).load()
    if match.tds_outside[0]:
        match.lines["salary_tds_outside"] = list(match.tds_outside)   # only shown: it moves no figure (sign 0)
    cash_income = [r["amount"] for r in match.income_outside if paise(r.get("amount"))]
    if cash_income:   # Pocket 4: cash / no-bank Other Income stays outside Audit
        match.lines["other_income_cash"] = [len(cash_income), money(sum(cash_income))]
    if match.tds_cash_part[0]:
        match.lines["salary_tds_cash_part"] = list(match.tds_cash_part)   # Pocket 3: bank + cash in one period (only shown, sign 0)
    biz = await business_of(user, start, end, match.book.sites)
    tally_kharcha, tally_income = match.totals()
    lines, effect = [], {"kharcha": 0, "income": 0}
    for key, (label, b_side, t_side, side, sign) in LINES.items():
        count, amount = match.lines.get(key) or (0, 0.0)
        if not count:
            continue
        if key in SALARY_LINES and not biz["salary_paid_rule"]:
            sign, b_side = 0, "Salary kharcha me pehle hi (kamaai ke hisaab se)"
        diff = paise(amount) * sign
        sides = ("kharcha", "income") if side == "both" else (side,)
        for s in sides:
            effect[s] += diff
        lines.append({"key": key, "label": label, "business": b_side, "tally": t_side, "count": count, "amount": money(amount),
                      "kharcha_effect": money(diff / 100) if "kharcha" in sides else 0, "income_effect": money(diff / 100) if "income" in sides else 0})
    gap = {"kharcha": paise(biz["kharcha"]) - paise(tally_kharcha), "income": paise(biz["income"]) - paise(tally_income)}
    gap["profit"] = gap["income"] - gap["kharcha"]
    effect["profit"] = effect["income"] - effect["kharcha"]
    outside = [r for r in match.skipped]
    return {"filters": {"date_from": start, "date_to": end}, "business": biz,
            "tally": {"kharcha": tally_kharcha, "income": tally_income, "profit": money(tally_income - tally_kharcha), "vouchers": len(match.vouchers)},
            "gap": {k: money(v / 100) for k, v in gap.items()}, "lines": lines,
            "explained": {k: money(v / 100) for k, v in effect.items()},
            "rest": {k: money((gap[k] - effect[k]) / 100) for k in gap},
            "not_in_file": {"count": len(match.not_audit), "skipped": len(outside), "skipped_amount": money(sum(abs(r["amount"] or 0) for r in outside))},
            "note": "Sirf dekhne ke liye: is card se koi entry, report ya figure nahi badalta. Tally ki rakam = is period ki saari In Audit entries agar file se jaayen. "
                    "'Baaki farak' = party bill / payment ka tareeka, cash entries, staff advance, interest jaise doosre rule."}
