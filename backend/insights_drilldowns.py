"""Company Insights card drilldowns built from the SAME Insights computation (owner's profit rulebook), so a card and its drilldown always agree."""
from collections import defaultdict

from deps import db
from kharcha_live import advance_in_total
from supplier_settlement import money
from rejected_rule import counting

CUR = "currency"


def _col(key, label, width, kind=CUR):
    return {"key": key, "label": label, "type": kind, "width": width}


async def _insights(user, df, dt, s_filter):
    from routers.reports_simple import company_detailed_analysis
    return await company_detailed_analysis(date_from=df, date_to=dt, site_ids=",".join(s_filter) if s_filter else None,
                                           party_types=None, include_office="true", view=None, user=user)


def _kpi(data, drilldown_type):
    return next(k for k in data["kpis"] if k.get("drilldown_type") == drilldown_type)


def _margin(part, whole):
    return f"{round(part / whole * 100, 1) if whole else 0}%"


def _breakdown(kpi):
    """Component rows of a card's own formula breakdown (sub-lines '↳' and the '=' total excluded)."""
    rows = kpi["details"]["extra_sections"][0]["rows"]
    return [r for r in rows if not str(r["label"]).strip().startswith(("↳", "=")) and isinstance(r["value"], (int, float))]


async def components_drilldown(user, df, dt, s_filter, drilldown_type, title, gradient):
    data = await _insights(user, df, dt, s_filter)
    kpi = _kpi(data, drilldown_type)
    rows = _breakdown(kpi)
    groups = [{"key": r["label"], "label": r["label"], "subtotals": {"amount": money(r["value"])},
               "rows": [{"component": r["label"], "amount": money(r["value"])}]} for r in rows if r["value"]]
    return {"config": {"title": title, "gradient": gradient, "search_placeholder": ""},
            "grand_totals": [{"label": kpi["label"], "value": money(kpi["value"]), "type": CUR}, {"label": "Components", "value": len(groups), "type": "count"}],
            "columns": [_col("component", "Cost Component", "60%", "text"), _col("amount", "Amount", "40%")], "groups": groups}


def company_income(data):
    """The company's own Other Income (no site) as the Company Analysis card shows it (its 'Company ki apni' section)."""
    kpi = next((x for x in data["kpis"] if x.get("drilldown_type") == "income_total"), {})
    own = [r["value"] for s in ((kpi.get("details") or {}).get("extra_sections") or []) if str(s.get("title")).startswith("Company ki apni") for r in s["rows"]]
    return money(own[0]) if own else 0.0


async def profit_drilldown(user, df, dt, s_filter, net):
    data = await _insights(user, df, dt, s_filter)
    comp, kpi = data["profit_components"], _kpi(data, "profit_net" if net else "profit_gross")
    groups = []
    for r in data["site_table"]:
        if r["is_office"] and not net:
            continue
        income = r["income_from_source"] if net else 0
        adv = r.get("advance_to_supplier", 0) if advance_in_total() else 0.0   # owner 2026-12-07: supplier advance only shown
        rule = money(adv + r.get("transfer_kharcha", 0) - r.get("transfer_income", 0)) if r.get("transfer_pairs") is not None else 0.0
        pc = money(r.get("pc_cost", 0))   # R-BUG-271: the card takes PC off too
        profit = money(r["effective_revenue"] + income - r["total_bill_value"] - r["non_supplier_cost"] - r["other_cost"] - pc - rule)
        groups.append({"key": r["site_id"], "label": r["site_name"], "subtotals": {"profit": profit, "margin": _margin(profit, r["effective_revenue"] + income)},
                       "status": "settled" if profit >= 0 else "due", "status_label": "PROFIT" if profit >= 0 else "LOSS",
                       "rows": [{"eff_revenue": money(r["effective_revenue"]), "other_income": money(income), "bills": money(r["total_bill_value"]),
                                 "payments": money(r["non_supplier_cost"]), "other_cost": money(r["other_cost"]), "pc": pc, "advance_transfer": rule, "profit": profit,
                                 "margin": _margin(profit, r["effective_revenue"] + income)}]})
    groups.sort(key=lambda g: -g["subtotals"]["profit"])
    on_sites = sum(r.get("interest_paid", 0) for r in data["site_table"] if net or not r["is_office"])   # already in those sites' Other cost
    company = [("Loan interest paid (no site)", money(comp["interest"] - on_sites)), ("FD principal loss", comp["fd_loss"]), ("Unallocated salary (no site)", comp["salary_company_level"])]
    own = company_income(data) if net else 0.0   # R-BUG-271: the company's own Other Income (no site) is in Net Profit, so it is a company row too
    rest = money(kpi["value"] - sum(g["subtotals"]["profit"] for g in groups) + sum(v for _, v in company) - own)
    if not net and rest:
        company.append(("Office revenue / rounding", -rest))
    if own or any(v for _, v in company):
        total = money(own - sum(v for _, v in company))
        lines = [{"eff_revenue": 0, "other_income": money(own), "bills": 0, "payments": 0, "other_cost": 0, "pc": 0, "advance_transfer": 0, "profit": money(own),
                  "margin": "Company Other Income (kisi site ka nahi)"}] if own else []
        groups.append({"key": "company", "label": "Company-level (not on a site)", "subtotals": {"profit": total, "margin": "—"},
                       "status": "due" if total < 0 else "settled", "status_label": "COMPANY",
                       "rows": lines + [{"eff_revenue": 0, "other_income": 0, "bills": 0, "payments": 0, "other_cost": money(v), "pc": 0, "advance_transfer": 0, "profit": money(-v), "margin": label}
                                        for label, v in company if v]})
    columns = [_col("eff_revenue", "Revenue", "12%"), _col("other_income", "Other income", "11%"), _col("bills", "Bills", "11%"),
               _col("payments", "Payments & advances", "13%"), _col("other_cost", "Other cost", "12%"),
               _col("advance_transfer", "Supplier adv. + transfer (net)", "13%"), _col("profit", "Profit", "14%"), _col("margin", "Margin / line", "14%", "text")]
    if any(row.get("pc") for g in groups for row in g["rows"]):
        columns.insert(5, _col("pc", "PC", "8%"))
    if not net:
        columns.pop(1)
    return {"config": {"title": "Net Profit — Full P&L (All Sites)" if net else "Gross Profit — Site-wise P&L (Office excluded)",
                       "gradient": ["#92400e", "#78350f"] if net else ["#b45309", "#92400e"], "search_placeholder": "Search site..."},
            "grand_totals": [{"label": "Net Profit" if net else "Gross Profit", "value": money(kpi["value"]), "type": CUR},
                             {"label": "Margin", "value": _margin(kpi["value"], comp["revenue"] + (comp["other_income"] if net else 0)), "type": "text"}],
            "columns": columns, "groups": groups}


async def salary_drilldown(user, df, dt, s_filter):
    from status_salary import salary_components
    data = await _insights(user, df, dt, s_filter)
    sites = [r["site_id"] for r in data["site_table"]]
    sal = await salary_components(user["company_id"], df, dt, sites, user)
    staff = defaultdict(lambda: {"earned": 0.0, "paid": 0.0, "tds": 0.0})
    for r in sal["earned_rows"]:   # Pocket 4: sal["rows"] is the kharcha (paid + Salary TDS deposited); earned stays the staff's baaki
        staff[r["category"]]["earned"] += r["amount"]
    for r in sal["cash_rows"]:
        staff[r["category"]]["paid"] += r["amount"]
    for r in sal["rows"] if sal["paid_rule"] else []:
        if r.get("source_type") == "salary_tds":
            staff[r["category"]]["tds"] += r["amount"]
    if sal["unallocated_earned_cost"]:
        staff["Unallocated slips (no site)"]["earned"] += sal["unallocated_earned_cost"]
    groups = []
    for name, v in sorted(staff.items(), key=lambda kv: -kv[1]["earned"]):
        earned, paid, tds = money(v["earned"]), money(v["paid"]), money(v["tds"])
        pending = money(earned - paid - tds)
        line = {"earned": earned, "paid": paid, "tds": tds, "pending": pending}
        groups.append({"key": name, "label": name, "subtotals": line,
                       "status": "settled" if pending <= 0 else "due", "status_label": "PAID" if pending <= 0 else "DUE", "rows": [dict(line)]})
    kpi_total = money(_kpi(data, "cost_salary")["value"])
    paid_total = money(sum(g["subtotals"]["paid"] for g in groups))
    if sal["paid_rule"]:
        earned_total = money(sum(g["subtotals"]["earned"] for g in groups))
        tds_total = money(sum(g["subtotals"]["tds"] for g in groups))
        return {"config": {"title": "Salary — Paid + TDS jama (kharcha) vs Earned (baaki), Staff-wise", "gradient": ["#7c3aed", "#6d28d9"], "search_placeholder": "Search staff..."},
                "grand_totals": [{"label": "Salary kharcha (paid + TDS jama)", "value": kpi_total, "type": CUR}, {"label": "Salary Paid (cash)", "value": paid_total, "type": CUR},
                                 {"label": "Salary TDS jama (Govt ko)", "value": tds_total, "type": CUR},
                                 {"label": "Salary Earned (sirf baaki)", "value": earned_total, "type": CUR},
                                 {"label": "Earned − Paid − TDS jama", "value": money(earned_total - paid_total - tds_total), "type": CUR}],
                "columns": [_col("earned", "Earned (baaki)", "25%"), _col("paid", "Paid (kharcha)", "25%"), _col("tds", "TDS jama (kharcha)", "25%"),
                            _col("pending", "Earned − paid − TDS", "25%")], "groups": groups}
    earned_total = kpi_total
    return {"config": {"title": "Salary — Earned (cost) vs Paid (cash), Staff-wise", "gradient": ["#7c3aed", "#6d28d9"], "search_placeholder": "Search staff..."},
            "grand_totals": [{"label": "Salary Earned (cost)", "value": earned_total, "type": CUR}, {"label": "Salary Paid (cash)", "value": paid_total, "type": CUR},
                             {"label": "Earned − Paid", "value": money(earned_total - paid_total), "type": CUR}],
            "columns": [_col("earned", "Earned (cost)", "34%"), _col("paid", "Paid (cash)", "33%"), _col("pending", "Earned − paid", "33%")], "groups": groups}


async def interest_paid_drilldown(user, df, dt, s_filter, data):
    """Kharcha Pocket 5: byaaj diya, loan-wise; principal never kharcha."""
    from expense_interest_rows import interest_paid_rows
    by_loan = defaultdict(list)
    for r in await interest_paid_rows(user, df, dt, ",".join(s_filter) if s_filter else None):
        by_loan[r["loan_id"]].append(r)
    loans = {l["id"]: l for l in await db.loans_v2.find({"company_id": user["company_id"], "id": {"$in": list(by_loan)}}, {"_id": 0}).to_list(None)}
    groups = []
    for lid, items in by_loan.items():
        loan, paid = loans.get(lid, {}), money(sum(i["amount"] for i in items))
        groups.append({"key": lid, "label": loan.get("loan_name") or loan.get("loan_no") or lid, "subtotals": {"interest": paid},
                       "status": "settled", "status_label": "CLOSED" if str(loan.get("status")).lower() == "closed" else "ACTIVE",
                       "rows": [{"period": f"{i['date']} · {i['category']}", "interest_due": i["amount"]} for i in sorted(items, key=lambda i: i["date"])]})
    groups.sort(key=lambda g: -g["subtotals"]["interest"])
    return {"config": {"title": "Loan Interest — Byaaj diya (sirf yahi kharcha, mool nahi)", "gradient": ["#b45309", "#92400e"], "search_placeholder": "Search loan..."},
            "grand_totals": [{"label": "Interest paid (kharcha)", "value": money(_kpi(data, "finance_interest")["value"]), "type": CUR},
                             {"label": "Loans", "value": len(groups), "type": "count"}],
            "columns": [_col("period", "Date · kya", "60%", "text"), _col("interest_due", "Byaaj diya", "40%")], "groups": groups}


async def interest_drilldown(user, df, dt, s_filter):
    from expense_interest_rows import interest_paid_rule, interest_rows
    data = await _insights(user, df, dt, s_filter)
    if interest_paid_rule():
        return await interest_paid_drilldown(user, df, dt, s_filter, data)
    rows, missing = await interest_rows(user, df, dt)
    by_loan = defaultdict(list)
    for r in rows:
        by_loan[r["source_id"]].append(r)
    legacy = [m["source_id"] for m in missing if m.get("source_type") == "loan"]
    sched = await db.loan_schedule_v2.find({"loan_id": {"$in": legacy}, "period_end_date": {"$gte": df, "$lte": dt}}, {"_id": 0}).to_list(None) if legacy else []
    for s in sched:
        by_loan[s["loan_id"]].append({"date": s.get("period_end_date"), "period_from": s.get("period_start_date") or "", "amount": money(s.get("interest_due_final"))})
    loans = {l["id"]: l for l in await db.loans_v2.find({"company_id": user["company_id"], "id": {"$in": list(by_loan)}}, {"_id": 0}).to_list(None)}
    paid = defaultdict(float)
    from rejected_rule import counting
    for p in await db.loan_payments_v2.find(counting({"loan_id": {"$in": list(by_loan)}, "date": {"$gte": df, "$lte": dt}}), {"_id": 0, "loan_id": 1, "allocation_interest": 1}).to_list(None):
        paid[p["loan_id"]] += p.get("allocation_interest") or 0
    groups = []
    for lid, items in by_loan.items():
        loan = loans.get(lid, {})
        earned = money(sum(i["amount"] for i in items))
        groups.append({"key": lid, "label": loan.get("loan_name") or loan.get("loan_no") or lid,
                       "subtotals": {"interest": earned, "paid": money(paid[lid]), "status": str(loan.get("status", "")).lower()},
                       "status": "settled" if money(paid[lid]) >= earned else "due", "status_label": "CLOSED" if str(loan.get("status")).lower() == "closed" else "ACTIVE",
                       "rows": [{"period": f"{i.get('period_from') or ''} → {i.get('date') or ''}", "interest_due": money(i["amount"])} for i in items]})
    groups.sort(key=lambda g: -g["subtotals"]["interest"])
    total = money(_kpi(data, "finance_interest")["value"])
    return {"config": {"title": "Loan Interest — Earned in the Period (paid or not)", "gradient": ["#b45309", "#92400e"], "search_placeholder": "Search loan..."},
            "grand_totals": [{"label": "Interest Earned (cost)", "value": total, "type": CUR},
                             {"label": "Interest Paid (cash)", "value": money(sum(paid.values())), "type": CUR}, {"label": "Loans", "value": len(groups), "type": "count"}],
            "columns": [_col("period", "Period", "60%", "text"), _col("interest_due", "Interest earned", "40%")], "groups": groups}


async def income_drilldown(user, df, dt, s_filter, source_key=None):
    data = await _insights(user, df, dt, s_filter)
    names = {r["site_id"]: r["site_name"] for r in data["site_table"]}
    own = [] if s_filter else ["", None]   # Pocket 4: the company's own income (no site) only in the whole-company view, same as the card
    q = {"company_id": user["company_id"], "income_date": {"$gte": df, "$lte": dt}, "auto_source": {"$ne": "fd_interest"}, "site_id": {"$in": list(names) + own}}
    groups_raw = defaultdict(list)
    for d in await db.other_income.find(counting(q), {"_id": 0}).to_list(None):
        groups_raw[d.get("income_source") or "Other"].append({"date": str(d.get("income_date", ""))[:10], "site": names.get(d.get("site_id")) or ("Company (kisi site ka nahi)" if not d.get("site_id") else ""),
                                                             "description": d.get("description") or d.get("remarks") or "", "amount": money(d.get("total_amount"))})
    fq = {"company_id": user["company_id"], "income_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": list(names)}}
    for f in await db.fd_income.find(counting(fq), {"_id": 0}).to_list(None):
        groups_raw["FD interest"].append({"date": str(f.get("income_date", ""))[:10], "site": names.get(f.get("site_id"), ""),
                                          "description": f.get("fd_number") or "FD interest", "amount": money(f.get("amount"))})
    if source_key:
        groups_raw = {k: v for k, v in groups_raw.items() if k == source_key}
    groups = [{"key": k, "label": k, "subtotals": {"amount": money(sum(r["amount"] for r in v)), "count": len(v)},
               "rows": sorted(v, key=lambda r: r["date"], reverse=True)} for k, v in groups_raw.items()]
    groups.sort(key=lambda g: -g["subtotals"]["amount"])
    total = money(sum(g["subtotals"]["amount"] for g in groups))
    return {"config": {"title": f"Other Income — {source_key}" if source_key else "Other Income (incl. FD interest)", "gradient": ["#059669", "#047857"],
                       "search_placeholder": "Search..."},
            "grand_totals": [{"label": "Total Income", "value": total, "type": CUR}, {"label": "Entries", "value": sum(len(g["rows"]) for g in groups), "type": "count"}],
            "columns": [_col("date", "Date", "14%", "date"), _col("site", "Site", "22%", "text"), _col("description", "Description", "40%", "text"), _col("amount", "Amount", "24%")],
            "groups": groups}
