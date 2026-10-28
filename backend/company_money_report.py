"""Cash positions and trade liability are separate sourced measures, never a plug."""
import asyncio

from bank_ledger import bank_book, _compute_bank_book
from financial_report_common import complete, period_bounds, report, scoped
from reconciliation_proof import balance_proof
from site_due_report import site_due_report
from supplier_settlement import money
from wallet_report_views import wallet_view


async def company_money_report(user, site_ids=None, date_from=None, date_to=None):
    end, _ = period_bounds(date_from, date_to)
    scope = scoped(user, site_ids)
    selected = scope.get("site_id", {}).get("$in", [])
    bounds = {"$lte": end, **({"$gte": date_from} if date_from else {})}
    bank_call = (_compute_bank_book(user["company_id"], date_from=date_from, date_to=end, site_ids=selected)
                 if selected else bank_book(user["company_id"], date_from=date_from, date_to=end))
    bank, cash, due, receipts, payments = await asyncio.gather(
        bank_call, wallet_view("wallet-balances", user, {"site_ids": site_ids, "date_from": date_from, "date_to": end}),
        site_due_report(user, site_ids, date_from, end),
        complete("govt_receipts", {**scope, "receipt_date": bounds}),
        complete("payments", {**scope, "payment_date": bounds}))
    received = money(sum(row.get("net_amount", 0) for row in receipts))
    paid = money(sum(row.get("amount", 0) for row in payments))
    cash_total = cash["sections"]["summary"]["total_balance"]
    summary = {"government_net_received": received, "payment_register_paid": paid,
               "trade_liability": due["tiles"]["total_due"], "cash_custody_balance": cash_total,
               ("site_bank_movement_balance" if selected else "company_bank_closing_balance"): bank["total_balance"]}
    proofs = [balance_proof(row["bank_id"], row["bank_name"], opening=row["opening_balance"],
              introduced=row["opening_introduced"], increases=row["total_credit"], decreases=row["total_debit"],
              closing=row["closing_balance"], source_ids=[row["bank_id"]]) for row in bank["banks"]]
    result = report("Company Money Positions", date_from, end, summary,
        basis="Government receipts, payment-register cash and trade obligations are distinct. Selected-site bank figures are attributed movements, not ownership of the company's bank balance. Cash wallets are custody, not additional income.",
        bank_positions=bank["banks"], bank_proofs=proofs, trade_positions=due["table"],
        wallet_positions=cash["sections"]["breakdown"], reconciliation=[*proofs, *cash["sections"]["reconciliation"]],
        trade_invoice_positions=due["invoice_positions"], trade_payment_sources=due["payment_sources"],
        trade_settlement_events=due["settlement_events"],
        missing_history=cash["sections"]["missing_history"])
    result["bank_scope"] = bank["basis"]
    # Stable compatibility names; the native renderer uses the explicit summary.
    result["tiles"] = {"total_received": received, "total_paid": paid, "total_due": due["tiles"]["total_due"],
                       "bank_balance": None if selected else bank["total_balance"], "cash_balance": cash_total}
    result["table"] = due["table"]
    return result