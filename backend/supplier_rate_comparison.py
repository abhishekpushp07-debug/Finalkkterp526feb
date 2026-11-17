"""V46: supplier rate comparison per item/unit, built from the same billed-line aggregates as Q04.

Materials (lines linked to an item master record) are ranked; fees, charges and services stay in their own group."""
from collections import defaultdict

from financial_report_common import complete, report
from purchase_item_reports import item_purchase_report
from supplier_settlement import money


async def rate_comparison(user, start, end, site_id, item_name=None):
    base = await item_purchase_report(user, start, end, site_id, None, None, rates=True)
    wanted = (item_name or "").strip().casefold()
    rows = [r for r in base["sections"]["by_supplier_item"] if not wanted or wanted in (r["item"] or "").casefold()]
    masters = {i["id"] for i in await complete("items", {"company_id": user["company_id"], "id": {"$in": list({r["item_id"] for r in rows})}},
                                                projection={"_id": 0, "id": 1})}
    groups = defaultdict(list)
    for r in rows:
        groups[(r["item_id"], r["unit"], r["rate_basis"])].append(r)
    comparisons, supplier_rates, fees = [], [], []
    for (item_id, unit, basis), suppliers in groups.items():
        group = "material" if item_id in masters else "fee_or_charge"
        ranked = sorted(suppliers, key=lambda r: (r["weighted_rate"] is None, r["weighted_rate"] or 0, r["supplier"]))
        rates = [r["weighted_rate"] for r in ranked if r["weighted_rate"] is not None]
        best = ranked[0] if rates else None
        for rank, r in enumerate(ranked, 1):
            known = rates and r["weighted_rate"] is not None and r["quantity"] is not None
            (supplier_rates if group == "material" else fees).append({**{k: r[k] for k in ("supplier_id", "supplier", "item_id", "item", "unit", "rate_basis", "quantity",
                "verified_line_value", "weighted_rate", "min_rate", "max_rate", "latest_rate", "latest_date", "source_count", "sources")},
                "group": group, "rank": rank,
                "above_best_pct": round((r["weighted_rate"] - rates[0]) / rates[0] * 100, 2) if rates and rates[0] and r["weighted_rate"] is not None else None,
                "paid_above_best": money((r["weighted_rate"] - rates[0]) * r["quantity"]) if known else None})
        if group == "material":
            comparisons.append({"item_id": item_id, "item": suppliers[0]["item"], "unit": unit, "rate_basis": basis, "group": group, "suppliers_compared": len(ranked),
                "best_supplier": best["supplier"] if best else None, "best_rate": rates[0] if rates else None, "highest_rate": rates[-1] if rates else None,
                "spread_pct": round((rates[-1] - rates[0]) / rates[0] * 100, 2) if len(rates) > 1 and rates[0] else None})
    comparisons.sort(key=lambda r: (r["item"], r["unit"]))
    supplier_rates.sort(key=lambda r: (r["item"], r["unit"], r["rank"]))
    fees.sort(key=lambda r: (r["item"], r["unit"], r["rank"]))
    extra = [r["paid_above_best"] for r in supplier_rates]
    summary = {"items_compared": len(comparisons), "items_with_multiple_suppliers": sum(r["suppliers_compared"] > 1 for r in comparisons),
        "supplier_item_pairs": len(supplier_rates), "paid_above_best_rate": None if any(v is None for v in extra) else money(sum(extra)),
        "fee_and_charge_lines": len(fees), "invoice_count": base["sections"]["summary"]["invoice_count"]}
    return report("Supplier Rate Comparison", start, base["period"]["to"], summary,
        basis="Materials = billed lines linked to an item master record; ranked by weighted rate (billed line value / quantity) per supplier, item and unit (same aggregates as Q04). Fees, charges and services are listed separately and never ranked against materials. Different units or rate bases are never pooled; unbilled receipts are excluded.",
        comparisons=comparisons, supplier_rates=supplier_rates, fees_and_charges=fees, missing_history=base["sections"]["missing_history"])
