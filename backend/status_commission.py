"""Office-owned dated commission facts reused by Status and its drilldown."""
from collections import defaultdict
from deps import db
from p2_reporting import complete, commission_rows
from supplier_settlement import money
from rejected_rule import counting


async def commission_components(company_id, start, end, site_ids):
    deals = await complete("p2_deals", {"company_id": company_id,
        "$expr": {"$in": [{"$ifNull": ["$office_site_id", "$site_id"]}, site_ids]}})
    ids = [row["id"] for row in deals]
    posts = await complete("p2_expenses", counting({"company_id": company_id, "p2_deal_id": {"$in": ids}})) if ids else []
    by_deal = defaultdict(list)
    for post in posts:
        by_deal[post["p2_deal_id"]].append(post)
    rows = commission_rows([{**deal, "_expenses": by_deal[deal["id"]]} for deal in deals], start, end)
    result = defaultdict(lambda: {"total": 0, "count": 0})
    for row in rows:
        result[row["site_id"]]["total"] += row["commission_amount"]
        result[row["site_id"]]["count"] += 1
    for values in result.values():
        values["total"] = money(values["total"])
    return dict(result), rows