"""Q16 Company Money Summary: separate dated blocks (liquid money, payables, receivables, deposits, guarantee exposure, period flows); never one grand total."""
import asyncio

from company_cash_report import consolidated, custody, split_accounts, total
from financial_report_common import period_bounds, report
from instrument_reports import instrument_report
from liability_reports import balance_report
from supplier_settlement import money


def block(key, block_name, label, amount, as_of, basis):
    return {"key": key, "block": block_name, "label": label, "amount": amount, "as_of": as_of, "basis": basis}


async def positions_data(user, start, end, sites):
    end, _ = period_bounds(start, end)
    c, balances, fd, bg = await asyncio.gather(custody(user, start, end, sites), balance_report(user, start, end, sites),
                                               instrument_report(user, "fd_summary", start, end, sites), instrument_report(user, "bg_summary", start, end, sites))
    s = balances["sections"]["summary"]
    accounts, off = split_accounts(c)
    bank = [a for a in accounts if a["account_type"] == "Bank"]
    cash = [a for a in accounts if a["account_type"] != "Bank"]
    known = lambda rows: None if any(a["closing"] is None for a in rows) else money(sum(a["closing"] for a in rows))  # noqa: E731
    fd_s, bg_s = fd["sections"]["summary"], bg["sections"]["summary"]
    flows = consolidated(c)
    bank_label = "Bank entries of your sites (net)" if c["site_view"] else "Bank balance"
    rows = [block("bank_balance", "Liquid money", bank_label, known(bank), end, "Bank books: opening + money in − money out"),
            block("cash_balance", "Liquid money", "Cash in wallets", known(cash), end, "Cash wallet ledgers"),
            block("liquid_money", "Liquid money", "Bank + cash", None if None in (known(bank), known(cash)) else money(known(bank) + known(cash)), end,
                  "Money you can use today (bank books + cash wallets)"),
            *([block("disabled_wallet_cash", "Liquid money", "Disabled wallets (not in total)", total(off, "closing"), end,
                     "Cash lying in disabled wallets; not counted in Cash in wallets or Bank + cash")] if total(off, "closing") else []),
            block("total_payables", "You owe", "Payables (suppliers, salary, loans, TDS, P2 refunds)", s["verified_gross_payables"], end,
                  "Every native obligation at the end date, gross"),
            block("total_receivables", "Owed to you", "Receivables (advances, govt recoverables, P2, prepaid)", s["verified_gross_receivables"], end,
                  "Every native asset to recover at the end date, gross"),
            block("deferred_claims", "Owed to you", "Retention claims not yet earned", s["verified_deferred_claims"], end, "Deferred govt retention"),
            block("fd_funded_principal", "Deposits", "FD principal (funded)", fd_s["verified_funded_principal_remaining"], end, "Funded FDs; record-only excluded"),
            block("fd_under_lien", "Deposits", "FD under BG lien", fd_s["verified_held_lien"], end, "Part of FD principal, not extra money"),
            block("fd_free_principal", "Deposits", "FD free to withdraw", fd_s["verified_withdrawable_principal"], end, "FD principal − lien"),
            block("bg_active_exposure", "Guarantee exposure", "Active bank guarantees", bg_s["verified_active_exposure"], end,
                  "Contingent exposure, not money you have or owe"),
            block("period_money_in", "Period flows", "Money in (period)", flows["money_in"], f"{start or 'start'} → {end}", "External money in, bank + cash"),
            block("period_money_out", "Period flows", "Money out (period)", flows["money_out"], f"{start or 'start'} → {end}", "External money out, bank + cash")]
    missing = [*balances["sections"]["missing_history"], *fd["sections"]["missing_history"], *bg["sections"]["missing_history"]]
    return {"rows": rows, "accounts": accounts, "disabled_wallets": off, "balances": balances["sections"], "fd": fd["sections"]["positions"], "bg": bg["sections"]["positions"],
            "missing": missing, "scope": c["scope"] + c["apart_note"], "end": end}


async def money_positions(user, start, end, sites):
    return (await positions_data(user, start, end, sites))["rows"]


async def company_money_report(user, site_ids=None, date_from=None, date_to=None):
    from company_profit_report import operands, population
    d, profit = await asyncio.gather(positions_data(user, date_from, date_to, site_ids), population(user, date_from, date_to, site_ids))
    p = operands(profit["rows"])
    summary = {r["key"]: r["amount"] for r in d["rows"]}
    summary.update(recognised_revenue=p["total_income"], source_cost=p["total_cost"], missing_history_count=len(d["missing"]) + len(profit["missing"]))
    b = d["balances"]
    return report("Company Money Summary", date_from, d["end"], summary,
                  basis=d["scope"] + "Each block has its own date and source and they are never added together: an FD under lien is part of the FD, "
                  "a bank guarantee is exposure (not money), and revenue/cost are for the period only (profit is in the profit reports).",
                  blocks=d["rows"], accounts=d["accounts"], **({"disabled_wallets": d["disabled_wallets"]} if d["disabled_wallets"] else {}), payables=b["payables"], receivables=b["receivables"], deferred_claims=b["deferred_claims"],
                  fd_positions=d["fd"], bg_positions=d["bg"], missing_history=[*d["missing"], *profit["missing"]])
