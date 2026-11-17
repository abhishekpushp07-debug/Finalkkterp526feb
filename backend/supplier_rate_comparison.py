"""V46: supplier rate comparison per item/unit, built from the same billed-line aggregates as Q04."""
from collections import defaultdict

from financial_report_common import report
from purchase_item_reports import item_purchase_report


async def rate_comparison(user, start, end, site_id, item_name=None):
    base = await item_purchase_report(user, start, end, site_id, None, None, rates=True)
    wanted = (item_name or "").strip().casefold()
    rows = [r for r in base["sections"]["by_supplier_item"] if not wanted or wanted in (r["item"] or "").casefold()]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["item_id"], r["unit"], r["rate_basis"])].append(r)
    comparisons, supplier_rates = [], []
    for (item_id, unit, basis), suppliers in groups.items():
        ranked = sorted(suppliers, key=lambda r: (r["weighted_rate"] is None, r["weighted_rate"] or 0, r["supplier"]))
        rates = [r["weighted_rate"] for r in ranked if r["weighted_rate"] is not None]
        best = ranked[0] if rates else None
        for rank, r in enumerate(ranked, 1):
            supplier_rates.append({**{k: r[k] for k in ("supplier_id", "supplier", "item_id", "item", "unit", "rate_basis", "quantity",
                "verified_line_value", "weighted_rate", "min_rate", "max_rate", "latest_rate", "latest_date", "source_count", "sources")},
                "rank": rank, "above_best_pct": round((r["weighted_rate"] - rates[0]) / rates[0] * 100, 2) if rates and rates[0] and r["weighted_rate"] is not None else None})
        comparisons.append({"item_id": item_id, "item": suppliers[0]["item"], "unit": unit, "rate_basis": basis, "suppliers_compared": len(ranked),
            "best_supplier": best["supplier"] if best else None, "best_rate": rates[0] if rates else None, "highest_rate": rates[-1] if rates else None,
            "spread_pct": round((rates[-1] - rates[0]) / rates[0] * 100, 2) if len(rates) > 1 and rates[0] else None})
    comparisons.sort(key=lambda r: (r["item"], r["unit"]))
    supplier_rates.sort(key=lambda r: (r["item"], r["unit"], r["rank"]))
    summary = {"items_compared": len(comparisons), "items_with_multiple_suppliers": sum(r["suppliers_compared"] > 1 for r in comparisons),
        "supplier_item_pairs": len(supplier_rates), "invoice_count": base["sections"]["summary"]["invoice_count"]}
    return report("Supplier Rate Comparison", start, base["period"]["to"], summary,
        basis="Weighted rate = billed line value / quantity per supplier, item and unit (same aggregates as Q04). Different units or rate bases are never pooled; unbilled receipts are excluded.",
        comparisons=comparisons, supplier_rates=supplier_rates, missing_history=base["sections"]["missing_history"])
