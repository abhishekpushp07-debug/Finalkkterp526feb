"""Q19 / Q20 / F06: liquid custody (bank books + cash wallets) from posted source lines; every line classified once by purpose.

External money in/out by purpose; wallet-to-wallet transfers are internal custody moves (never spend). Reversals/refunds stay in their
original purpose as minus amounts, so in − out per account always rolls opening (+ dated opening added) to closing.
"""
import asyncio
from collections import defaultdict

from bank_book_report import bank_book_report
from deps import db, get_payable_party_types
from financial_report_common import period_bounds, report, scoped
from supplier_settlement import money
from wallet_report_views import wallet_view

GROUPS = {"operating": "Operating", "investing": "Investing (FD)", "financing": "Financing (loans)", "other": "Other / adjustments"}
SALARY = {"salary", "salary_payout_reversal"}
ADVANCE = {"staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"}
# collection -> (group, purpose, direction, cost family the cash belongs to; None = not a cost family)
FIXED = {"govt_receipts": ("operating", "Government receipts", "in", None), "other_income": ("operating", "Other income", "in", None),
         "p2_receipts": ("operating", "P2 collections", "in", None), "loan_disbursements_v2": ("financing", "Loan drawdowns", "in", None),
         "fd_master": ("investing", "FD funded", "out", None), "bill_withholding_remittances": ("operating", "Individual TDS deposited", "out", "supplier_bills"),
         "salary_tds_deposits": ("operating", "Salary TDS deposited", "out", "salary"),
         "bg_charges": ("operating", "BG charges", "out", "bg_charges"), "expenses": ("operating", "Expenses (daily kharch)", "out", "daily_kharch"),
         "salary_payments": ("operating", "Salary paid", "out", "salary")}


def payment_purpose(p):
    module, party = p.get("source_module") or "", p.get("party_type") or ""
    if module in SALARY or p.get("payment_type") == "staff_salary":
        return "operating", "Salary paid"
    if module in ADVANCE or p.get("payment_type") == "staff_advance":
        return "operating", "Staff advances"
    if party in ("supplier", "labour_contractor", "subcontractor"):
        return "operating", "Supplier & contractor payments"
    if party == "government":
        return "operating", "Government fees paid"
    if party == "bank":
        return "operating", "Bank charges"
    return "operating", f"{(p.get('payment_type') or party or 'Other').replace('_', ' ').capitalize()} payments"


def cost_family(p, payable):
    """Which expense family a payment's cash settles (same rule as the expense population)."""
    module = p.get("source_module") or ""
    if module in SALARY or p.get("payment_type") == "staff_salary":
        return "salary"
    if module in ADVANCE or p.get("payment_type") == "staff_advance":
        return "advance"
    if p.get("source_expense_id"):
        return "daily_kharch"
    if p.get("party_type") in payable or p.get("cost_basis") == "liability_settlement":
        return "supplier_bills"
    return "payments"


def loan_parts(doc):
    """Signed principal / interest of a loan payment (reversals and refunds are already negative)."""
    return money(doc.get("allocation_principal") or 0), money(doc.get("allocation_interest") or 0)


async def docs(collection, ids):
    ids = [i for i in set(ids) if i]
    return {d["id"]: d for d in await db[collection].find({"id": {"$in": ids}}, {"_id": 0}).to_list(None)} if ids else {}


def flow(base, group, purpose, direction, amount, family=None):
    return {**base, "group": group, "group_label": GROUPS[group], "purpose": purpose, "direction": direction, "amount": money(amount), "family": family}


async def classify_bank(lines, payable):
    pay = await docs("payments", [l["event_id"] for l in lines if l["collection"] == "payments"])
    loans = await docs("loan_payments_v2", [l["event_id"] for l in lines if l["collection"] == "loan_payments_v2"]
                       + [p.get("source_loan_payment_id") for p in pay.values()])
    moves = await docs("fd_cash_movements", [l["event_id"] for l in lines if l["collection"] == "fd_cash_movements"])
    out = []
    for l in lines:
        if l["collection"] == "opening":
            continue
        base = {"date": l["date"], "account_id": l["bank_id"], "account": l["bank"], "account_type": "Bank", "party": l.get("party") or "",
                "reference": l.get("reference") or "", "detail": l.get("detail") or "", "entry": l["entry"],
                "source_type": l.get("source_type"), "source_id": l.get("source_id"), "event_id": l.get("event_id")}
        net_in = money(l["credit"] - l["debit"])
        col = l["collection"]
        loan = loans.get(l["event_id"]) if col == "loan_payments_v2" else loans.get(pay.get(l["event_id"], {}).get("source_loan_payment_id"))
        if loan:
            principal, interest = loan_parts(loan)
            rest = money(-net_in - principal - interest)  # any unallocated cash stays visible, never dropped
            out += [flow(base, "financing", "Loan principal repaid", "out", principal), flow(base, "financing", "Loan interest paid", "out", interest, "interest")]
            if rest:
                out.append(flow(base, "financing", "Loan payment (unallocated)", "out", rest))
        elif col == "fd_cash_movements":
            m = moves.get(l["event_id"], {})
            interest = money(m.get("interest_received") or 0)
            out += [flow(base, "investing", "FD principal returned", "in", money(net_in - interest)), flow(base, "investing", "FD interest received", "in", interest)]
        elif col == "payments":
            p = pay.get(l["event_id"], {})
            group, purpose = payment_purpose(p)
            out.append(flow(base, group, purpose, "out", -net_in, cost_family(p, payable)))
        else:
            group, purpose, direction, family = FIXED[col]
            out.append(flow(base, group, purpose, direction, net_in if direction == "in" else -net_in, family))
    return [r for r in out if r["amount"]]


async def classify_wallet(entries, names, payable):
    pay = await docs("payments", [e.get("source_payment_id") for e in entries])
    out = []
    for e in entries:
        signed = money(e["amount"] if e["entry_type"] == "CREDIT" else -e["amount"])
        kind = e.get("sub_type") or ""
        base = {"date": e["entry_date"], "account_id": e["wallet_id"], "account": names[e["wallet_id"]], "account_type": "Cash wallet",
                "party": e.get("paid_to_name") or e.get("counterparty_wallet_name") or "", "reference": e.get("entry_no") or "",
                "detail": e.get("purpose") or e.get("narration") or "", "entry": "reversal" if "REVERSAL" in kind else "credit" if signed > 0 else "debit",
                "source_type": "wallet", "source_id": e["wallet_id"], "event_id": e["id"]}
        if e.get("transfer_id"):
            out.append({**flow(base, "other", "Wallet transfers", "in" if signed > 0 else "out", abs(signed)), "internal": True})
        elif kind.startswith("EXPENSE"):
            out.append(flow(base, "operating", "Site & staff cash spend", "out", -signed, "wallet"))
        elif e.get("source_loan_disbursement_id"):
            out.append(flow(base, "financing", "Loan drawdowns", "in", signed))
        elif e.get("source_payment_id"):
            p = pay.get(e["source_payment_id"], {})
            group, purpose = payment_purpose(p)
            out.append(flow(base, group, purpose, "out", -signed, cost_family(p, payable)))
        elif e.get("source_module") == "expenses" or e.get("source_expense_id"):
            out.append(flow(base, "operating", "Expenses (daily kharch)", "out", -signed, "daily_kharch"))
        elif kind.startswith("PC_PAYMENT"):
            out.append(flow(base, "operating", "PC", "in" if signed > 0 else "out", abs(signed)))
        elif kind == "P2_COLLECTION" or e.get("p2_deal_id"):
            out.append(flow(base, "operating", "P2 collections", "in", signed))
        elif e.get("source_receipt_id"):
            out.append(flow(base, "operating", "Government receipts", "in", signed))
        else:
            label = "Cash adjustments (manual)" if kind == "ADJUSTMENT" else kind.replace("_", " ").capitalize() or "Other cash"
            out.append(flow(base, "other", label, "in" if signed > 0 else "out", abs(signed)))
    return [r for r in out if r["amount"]]


async def custody(user, start=None, end=None, sites=None):
    end, _ = period_bounds(start, end)
    selected = scoped(user, sites).get("site_id", {}).get("$in", [])
    book, cash, payable = await asyncio.gather(bank_book_report(user["company_id"], None, start, end, site_ids=selected or None),
                                               wallet_view("wallet-balances", user, {"site_ids": sites, "date_from": start, "date_to": end}),
                                               get_payable_party_types(user["company_id"]))
    wallets = cash["sections"]["breakdown"]
    names = {w["source_id"]: w["wallet_name"] for w in wallets}
    entry_ids = [x["entry_id"] for x in cash["sections"]["sources"]]
    entries = await db.roznamcha_entries.find({"company_id": user["company_id"], "id": {"$in": entry_ids}}, {"_id": 0}).to_list(None) if entry_ids else []
    lines = await classify_bank(book["sections"]["entries"], payable) + await classify_wallet(entries, names, payable)
    lines.sort(key=lambda r: (r["date"], r["account_type"], r["account"], r["purpose"]))
    accounts = [{"account_id": b["bank_id"], "account": b["bank"], "account_type": "Bank", "opening": b["opening"],
                 "opening_introduced": b["opening_introduced"], "closing": b["closing"]} for b in book["sections"]["by_bank"]]
    accounts += [{"account_id": w["source_id"], "account": w["wallet_name"], "account_type": "Cash wallet", "opening": w["opening_balance"],
                  "opening_introduced": w["opening_introduced"], "closing": w["current_balance"], **({} if w["active"] else {"disabled": True})} for w in wallets]
    for a in accounts:
        mine = [r for r in lines if r["account_id"] == a["account_id"]]
        ext, internal = [r for r in mine if not r.get("internal")], [r for r in mine if r.get("internal")]
        a.update(money_in=money(sum(r["amount"] for r in ext if r["direction"] == "in")), money_out=money(sum(r["amount"] for r in ext if r["direction"] == "out")),
                 transfers_in=money(sum(r["amount"] for r in internal if r["direction"] == "in")),
                 transfers_out=money(sum(r["amount"] for r in internal if r["direction"] == "out")), entries=len(mine))
        known = None not in (a["opening"], a["closing"])
        a["difference"] = money(a["opening"] + a["opening_introduced"] + a["money_in"] - a["money_out"] + a["transfers_in"] - a["transfers_out"] - a["closing"]) if known else None
    site_view = bool(selected)
    return {"lines": lines, "accounts": accounts, "start": start, "end": end, "site_view": site_view,
            "scope": ("Site view: bank entries allocated to your sites (no company bank opening) + your site/staff wallets. "
                      if site_view else "Company: every bank account + every cash wallet. "),
            "apart_note": "Disabled wallets are listed apart and are not in the opening / closing totals. " if any(a.get("disabled") for a in accounts) else ""}


def total(rows, key):
    return money(sum(r[key] for r in rows if r.get(key) is not None))


def by_purpose(lines, direction):
    groups = defaultdict(lambda: {"count": 0, "amount": 0.0, "bank": 0.0, "cash": 0.0})
    for r in lines:
        if r["direction"] != direction or r.get("internal"):
            continue
        g = groups[(r["group"], r["purpose"])]
        g["count"] += 1
        g["amount"] = money(g["amount"] + r["amount"])
        side = "bank" if r["account_type"] == "Bank" else "cash"
        g[side] = money(g[side] + r["amount"])
    return sorted(({"group": GROUPS[k[0]], "purpose": k[1], **v} for k, v in groups.items()), key=lambda r: -abs(r["amount"]))


def split_accounts(c):
    """(accounts in the totals, disabled wallets). Owner rule: a disabled wallet's cash is shown apart, never inside a total."""
    return [a for a in c["accounts"] if not a.get("disabled")], [a for a in c["accounts"] if a.get("disabled")]


def apart(off):
    return {"disabled_wallets": off} if off else {}


def consolidated(c):
    acc, off = split_accounts(c)
    s = {k: total(acc if k in ("opening", "closing") else c["accounts"], k)
         for k in ("opening", "opening_introduced", "money_in", "money_out", "transfers_in", "transfers_out", "closing")}
    s["net_external"] = money(s["money_in"] - s["money_out"])
    s["net_transfers"] = money(s["transfers_in"] - s["transfers_out"])
    s["account_count"] = len(c["accounts"])
    if any(a["opening"] is None or a["closing"] is None for a in acc):
        s["closing"] = None
    held = {"disabled_wallets_opening": total(off, "opening"), "disabled_wallets_closing": total(off, "closing")}
    if any(held.values()):
        s.update(held)   # (opening + this) + opening added + in − out ± transfers = (closing + this)
    return s


BASIS = ("Actual money only (bank books + cash wallets), on each entry's own date. Reversals/refunds are minus amounts in their original purpose; "
         "wallet-to-wallet transfers move custody and are not spend. Cost and profit are in the expense / profit reports.")


async def where_money_went(user, start=None, end=None, sites=None):
    c = await custody(user, start, end, sites)
    out = [r for r in c["lines"] if r["direction"] == "out" and not r.get("internal")]
    purposes = by_purpose(c["lines"], "out")
    summary = {"total_out": total(out, "amount"), "bank_out": total([r for r in out if r["account_type"] == "Bank"], "amount"),
               "cash_out": total([r for r in out if r["account_type"] != "Bank"], "amount"), "purpose_count": len(purposes),
               "reversal_count": sum(r["entry"] in ("reversal", "refund") for r in out),
               "internal_transfers": total([r for r in c["lines"] if r.get("internal") and r["direction"] == "out"], "amount")}
    return report("Where Money Went", start, c["end"], summary, basis=c["scope"] + BASIS, by_purpose=purposes, lines=out,
                  by_account=[{k: a[k] for k in ("account", "account_type", "money_out", "transfers_out")} | {"source_type": None} for a in c["accounts"]])


async def cashflow_simple(user, start=None, end=None, sites=None):
    c = await custody(user, start, end, sites)
    summary = consolidated(c)
    return report("Cashflow Simple", start, c["end"], summary, basis=c["scope"] + c["apart_note"] + "Opening + opening added + money in − money out ± wallet transfers = closing, per account. " + BASIS,
                  by_account=split_accounts(c)[0], **apart(split_accounts(c)[1]), money_in=by_purpose(c["lines"], "in"), money_out=by_purpose(c["lines"], "out"),
                  lines=[r for r in c["lines"] if not r.get("internal")], transfers=[r for r in c["lines"] if r.get("internal")])


async def cash_flow_statement(user, start=None, end=None, sites=None):
    c = await custody(user, start, end, sites)
    s = consolidated(c)
    rows = defaultdict(lambda: {"money_in": 0.0, "money_out": 0.0, "count": 0})
    for r in c["lines"]:
        if r.get("internal"):
            continue
        g = rows[(r["group"], r["purpose"])]
        g["count"] += 1
        g["money_in" if r["direction"] == "in" else "money_out"] = money(g["money_in" if r["direction"] == "in" else "money_out"] + r["amount"])
    order = list(GROUPS)
    statement = sorted(({"group": GROUPS[k[0]], "purpose": k[1], **v, "net": money(v["money_in"] - v["money_out"])} for k, v in rows.items()),
                       key=lambda r: (order.index(next(g for g in GROUPS if GROUPS[g] == r["group"])), -abs(r["net"])))
    nets = {g: money(sum(r["net"] for r in statement if r["group"] == GROUPS[g])) for g in GROUPS}
    monthly = defaultdict(lambda: {"money_in": 0.0, "money_out": 0.0})
    for r in c["lines"]:
        if not r.get("internal"):
            m = monthly[r["date"][:7]]
            key = "money_in" if r["direction"] == "in" else "money_out"
            m[key] = money(m[key] + r["amount"])
    summary = {"opening_liquid": s["opening"], "opening_introduced": s["opening_introduced"], "net_operating": nets["operating"],
               "net_investing": nets["investing"], "net_financing": nets["financing"], "net_other": nets["other"],
               "net_transfers": s["net_transfers"], "closing_liquid": s["closing"], "money_in": s["money_in"], "money_out": s["money_out"],
               **{k: s[k] for k in ("disabled_wallets_opening", "disabled_wallets_closing") if k in s}}
    return report("Cash Flow Statement", start, c["end"], summary,
                  basis=c["scope"] + c["apart_note"] + "Opening liquid money + opening added + operating + investing + financing + other ± transfers = closing. "
                  "FD release = principal back + interest (FD loss is not cash). Loan drawdown is financing money, not income. " + BASIS,
                  statement=statement, by_account=split_accounts(c)[0], **apart(split_accounts(c)[1]),
                  monthly=[{"month": k, **v, "net": money(v["money_in"] - v["money_out"])} for k, v in sorted(monthly.items())],
                  lines=[r for r in c["lines"] if not r.get("internal")])
