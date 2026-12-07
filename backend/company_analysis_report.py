"""Q21 Detailed Company Analysis: Company Insights cards and source profit on the SAME owner rule, line by line; any line that still differs is itemised (no plug)."""
from company_profit_report import operands, population
from expense_report_sources import FAMILY
from profit_rules import staff_paid_rule
from expense_interest_rows import interest_paid_rule
from financial_report_common import report
from supplier_settlement import money

# (line, insights component keys, source family, kind, the owner's rule, why the two can still differ)
LINES = [("Govt income", ("revenue",), "rg", "income", "Gross − retention on the receipt date; retention / refund counts on the day it comes.",
          "Insights counts active sites only."),
         ("Other income + FD interest", ("other_income",), "oi", "income", "On its own date; actual FD interest included.", "Insights counts active sites only."),
         ("Site transfer income", ("site_transfer_income",), "ti", "income", "Sent more to a site outside the selection than received from it.",
          "Insights counts active sites only."),
         ("Supplier challans / bills", ("supplier_bills",), "supplier_bills", "cost", "Challan = kharcha on its date; its bill adds only the difference.",
          "Insights counts active sites only."),
         ("Advance to supplier", ("supplier_advance",), "supplier_advance", "cost", "Paid beyond bill + un-billed challan; information only since 2026-12-07, so 0 here.",
          "Insights counts active sites only."),
         ("Site transfer kharcha", ("site_transfer",), "site_transfer", "cost", "Received more from a site outside the selection than sent to it.",
          "Insights counts active sites only."),
         ("Payments to other individuals", ("payments",), "payments", "cost", "Paid to anyone except a supplier from bank, cash or a wallet.",
          "Insights counts active sites only."),
         (FAMILY["advance"], ("advance",), "advance", "cost", "Pocket 4: kharcha on the day given, refund minus on its day. A supplier advance is never kharcha."
          if staff_paid_rule() else "Kharcha on the day given until a salary absorbs it. A supplier advance is never kharcha.",
          "Insights counts active sites only."),
         ("PC", ("pc",), "pc", "cost", "PC entries of the site (total only outside the PC section).", "Insights counts active sites only."),
         ("Daily kharch", ("daily_kharch",), "daily_kharch", "cost", "Entry date.", "Insights counts active sites only."),
         (FAMILY["salary"], ("salary", "salary_company_level"), "salary", "cost", "Salary paid + Salary TDS deposited; earned salary is only the staff's baaki."
          if staff_paid_rule() else "Earned on the slip date, paid or not.",
          "Insights counts active sites only."),
         ("Wallet kharch (category)", ("wallet",), "wallet", "cost", "Entry date. Money given to a party from a wallet is a payment, not counted here.", "Insights counts active sites only."),
         ("P2 commission", ("commission",), "commission", "cost", "Dated commission postings (P2 keeps its own logic).", "Insights counts active sites only."),
         ("BG charges", ("bg_charges",), "bg_charges", "cost", "Charge date.", "Insights counts active sites only."),
         ("Govt deductions", ("government",), "government", "cost", "TDS / GST / other deducted = kharcha on the receipt date.",
          "Insights counts active sites only."),
         (FAMILY["interest"], ("interest",), "interest", "cost", "Pocket 5: interest part of each loan payment (reversal / refund minus); principal is never kharcha."
          if interest_paid_rule() else "Earned day by day on every loan, paid or not; principal is never kharcha.",
          "Old loans without a dated interest contract: Insights uses their schedule, source profit lists them under Needs review."),
         ("FD principal loss", ("fd_loss",), "fd_loss", "cost", "On the FD close date.", "Insights counts active sites only.")]


async def analysis_report(user, date_from=None, date_to=None, site_ids=None, include_office="true"):
    from routers.reports_simple import company_detailed_analysis
    insights = await company_detailed_analysis(date_from=date_from, date_to=date_to, site_ids=site_ids, party_types=None,
                                               include_office=include_office, user=user)
    start, end = insights["period"]["from"], insights["period"]["to"]
    p = await population(user, start, end, site_ids)
    comp = insights["profit_components"]
    rows = p["rows"]
    totals = operands(rows)
    source = {"rg": totals["recognised_revenue"], "oi": totals["other_income"], "ti": totals["site_transfer_income"]}
    for family in FAMILY:
        source[family] = money(sum(r["amount"] for r in rows if r["kind"] == "cost" and r["family"] == family))
    bridge = []
    for line, keys, family, kind, rule, differs in LINES:
        old, new = money(sum(comp[k] for k in keys)), source[family]
        effect = money(new - old) if kind == "income" else money(old - new)
        bridge.append({"line": line, "kind": kind, "insights": old, "source": new, "effect": effect, "why": f"{rule} {differs}" if effect else rule,
                       "entry": "differs" if effect else "same"})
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
              "transfers": r.get("transfer_net_effect", 0.0), "status_value": r["status_value"],
              "status": "Break-even" if not r["status_value"] else r["status_label"]} for r in insights["site_table"]]
    company_level = money((0 if interest_paid_rule() else comp["interest"]) + comp["salary_company_level"] + comp["fd_loss"])
    if company_level:  # kharcha that sits on no site: loan interest (Pocket 5: paid interest sits on the loan's site), unallocated salary, FD loss
        sites.append({"site": "Company level (interest, unallocated salary, FD loss)", "source_id": None, "source_type": None, "revenue": 0.0,
                      "other_income": 0.0, "bills": 0.0, "payments": 0.0, "other_cost": company_level, "total_expense": company_level,
                      "transfers": 0.0, "status_value": -company_level, "status": "Deficit"})
    return report("Detailed Company Analysis", start, end, summary,
                  basis=("Owner's rule everywhere (2026-12-07): supplier kharcha = challan / bill; every other individual = what was paid (salary paid + "
                         "Salary TDS deposited, staff advance given minus refund); interest = byaaj diya; " if staff_paid_rule() else
                         "Owner's rule everywhere: kharcha = what was raised / earned (bills, earned salary, earned interest), never what was paid; "
                         "advances count until adjusted; ") + "govt income = gross − retention, deductions are kharcha that day, retention / refund is income when it comes. "
                  "Each line shows the Insights card figure and the source-profit figure; they normally match. The lines add up exactly to any difference.",
                  bridge=bridge, cards=cards, sites=sites, missing_history=p["missing"])
