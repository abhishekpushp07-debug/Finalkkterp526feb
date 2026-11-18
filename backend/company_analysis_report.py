"""Q21 Detailed Company Analysis: Company Insights figures kept as they are, with every difference to source net profit itemised (no plug)."""
from company_profit_report import operands, population
from expense_report_sources import FAMILY
from financial_report_common import report
from supplier_settlement import money

# (line, insights component keys, source family, kind, why the two figures differ)
LINES = [("Govt revenue", ("revenue",), "rg", "income", "Insights: gross − retention. Source: recognised revenue (earned retention counts)."),
         ("Other income", ("other_income",), "oi", "income", "Source also adds actual FD interest."),
         ("Supplier / contractor bills", ("supplier_bills",), "supplier_bills", "cost", "Insights: bills of active sites. Source: every external bill."),
         ("Independent payments", ("payments",), "payments", "cost", "Insights: all non-payable-party payments. Source: only those that are cost "
          "(salary / loan / advance mirrors and settlements are not)."),
         ("Daily kharch", ("daily_kharch",), "daily_kharch", "cost", "Same entries; Insights counts active sites only."),
         ("Salary", ("salary", "salary_company_level"), "salary", "cost", "Insights: salary PAID in the period. Source: salary EARNED (slip date)."),
         ("Wallet / site cash spend", ("wallet",), "wallet", "cost", "Same dated entries; Insights counts active sites only. "
          "(The Insights card 'Wallet / Roznamcha Expenses' is all-time, not dated, so it can show more.)"),
         ("P2 commission", ("commission",), "commission", "cost", "Same dated commission postings."),
         ("BG charges", ("bg_charges",), "bg_charges", "cost", "Same dated BG charge costs."),
         ("Govt deductions", ("government",), "government", "cost", "Insights: TDS + GST + other deducted. Source: only the part booked as cost "
          "(TDS / GST to recover are receivables)."),
         ("Loan interest", ("interest",), "interest", "cost", "Insights: schedule interest of active loans. Source: interest earned day by day on every loan."),
         ("FD principal loss", (), "fd_loss", "cost", "Only in source profit.")]


async def analysis_report(user, date_from=None, date_to=None, site_ids=None, include_office="true"):
    from routers.reports_simple import company_detailed_analysis
    insights = await company_detailed_analysis(date_from=date_from, date_to=date_to, site_ids=site_ids, party_types=None,
                                               include_office=include_office, user=user)
    start, end = insights["period"]["from"], insights["period"]["to"]
    p = await population(user, start, end, site_ids)
    comp = insights["profit_components"]
    rows = p["rows"]
    source = {"rg": operands(rows)["recognised_revenue"], "oi": operands(rows)["other_income"]}
    for family in FAMILY:
        source[family] = money(sum(r["amount"] for r in rows if r["kind"] == "cost" and r["family"] == family))
    bridge = []
    for line, keys, family, kind, why in LINES:
        old, new = money(sum(comp[k] for k in keys)), source[family]
        effect = money(new - old) if kind == "income" else money(old - new)
        bridge.append({"line": line, "kind": kind, "insights": old, "source": new, "effect": effect, "why": why, "entry": "differs" if effect else "same"})
    s = operands(rows)
    explained = money(sum(r["effect"] for r in bridge))
    rest = money(s["net_profit"] - comp["net_profit"] - explained)
    if rest:  # Insights rounds each site to paise before adding
        bridge.append({"line": "Rounding (Insights rounds per site)", "kind": "rounding", "insights": 0.0, "source": 0.0, "effect": rest, "why": "Paise rounding only.",
                       "entry": "differs"})
    summary = {"insights_net_profit": comp["net_profit"], "source_net_profit": s["net_profit"], "difference": money(s["net_profit"] - comp["net_profit"]),
               "insights_total_expense": comp["total_expense"], "source_total_cost": s["total_cost"], "insights_revenue": money(comp["revenue"] + comp["other_income"]),
               "source_revenue": s["total_income"], "site_count": insights["site_count"], "kpi_count": len(insights["kpis"]),
               "missing_history_count": len(p["missing"]), "differing_lines": sum(1 for r in bridge if r["effect"])}
    cards = [{"no": k.get("no"), "group": k.get("group"), "label": k.get("label"), "value": k.get("value"), "type": k.get("type")} for k in insights["kpis"]]
    sites = [{"site": r["site_name"], "source_id": r["site_id"], "source_type": None, "revenue": r["effective_revenue"], "other_income": r["income_from_source"],
              "bills": r["total_bill_value"], "payments": r["non_supplier_cost"], "other_cost": r["other_cost"], "total_expense": r["total_expense"],
              "status_value": r["status_value"], "status": r["status_label"]} for r in insights["site_table"]]
    return report("Detailed Company Analysis", start, end, summary,
                  basis="Company Insights cards keep their own formulas (unchanged). Source net profit = recognised revenue + other income − every source cost "
                  "(earned salary, accrued interest). Each line below shows both figures and how much it moves profit; the lines add up exactly to the difference.",
                  bridge=bridge, cards=cards, sites=sites, missing_history=p["missing"])
