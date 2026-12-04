"""Net changes for dashboard summaries when source entries are edited/checked."""
from collections import defaultdict

from materialization import _inc_summary
from rejected_rule import RULE_ON, counts

RULES = {
    "bills": ("bill_date", "grand_total", "bills"),
    "challans": ("challan_date", "grand_total", "challans"),
    "payments": ("payment_date", "amount", "payments"),
    "expenses": ("expense_date", "amount", "expenses"),
    "govt_receipts": ("receipt_date", "net_amount", "receipts"),
}


async def on_source_change(company_id, module, before, after):
    module = {"bill": "bills", "challan": "challans", "payment": "payments", "expense": "expenses", "receipt": "govt_receipts", "receipts": "govt_receipts"}.get(module, module)
    if module not in RULES:
        return
    date_field, amount_field, key = RULES[module]
    changes = defaultdict(lambda: defaultdict(float))
    for sign, document in [(-1, before), (1, after)]:
        if not document or (module in RULE_ON and not counts(document)):   # a final Rejected entry counts nowhere
            continue
        amount = document.get(amount_field)
        if amount is None:
            amount = document.get("total_amount", 0)
        for site in {None, document.get("site_id")}:
            delta = changes[(document[date_field][:10], site)]
            delta[f"kpis.{key}.count"] += sign
            delta[f"kpis.{key}.total"] += sign * amount
            delta[f"kpis.{key}.unchecked"] += sign * int(document.get("checked_status") in {"unchecked", "flagged"})
    for (date, site), delta in changes.items():
        if any(delta.values()):
            await _inc_summary(company_id, date, dict(delta), site)