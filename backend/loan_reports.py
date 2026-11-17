"""Loan reports share the source-driven interest engine; current status is not a cutoff."""
from fastapi import HTTPException
from financial_report_common import complete, scoped, group, period_bounds, inside, known_sum, report
from loan_positions import sources_for_loans, calculate_position
from supplier_settlement import money


async def loan_report(user, start=None, end=None, site_ids=None, loan_ids=None, *, statuses=None, keyword=None):
    end, previous = period_bounds(start, end)
    query = {**scoped(user, site_ids), "start_date": {"$lte": end}}
    if loan_ids:
        query["id"] = {"$in": loan_ids.split(",") if isinstance(loan_ids, str) else loan_ids}
    loans = await complete("loans_v2", query, 1000)
    if statuses and statuses.lower() != "all":
        selected = {"OPEN" if s.strip().upper() in ("ACTIVE", "OPEN") else s.strip().upper() for s in statuses.split(",")}
        loans = [l for l in loans if (l.get("status") == "CLOSED" and not l.get("closed_date")) or
            ("CLOSED" if l.get("closed_date") and l["closed_date"] <= end else "OPEN") in selected]
    if keyword:
        loans = [l for l in loans if keyword.casefold() in (l.get("id", "") + " " + l.get("loan_no", "")).casefold()]
    sources = await sources_for_loans(loans)
    positions, schedules, payments, draws, missing = [], [], [], [], []
    for loan in loans:
        events = sources[loan["id"]]
        row = {"source_id": loan["id"], "source_type": "loan", "loan_no": loan.get("loan_no", ""), "loan_name": loan.get("loan_name", ""),
            "lender": loan.get("lender_name", ""), "lender_party_id": loan.get("lender_party_id"),
            "site_id": loan.get("site_id"), "approved_principal": money(loan["principal_amount"]), "start_date": loan["start_date"]}
        fields = ("principal_outstanding", "interest_accrued_total", "interest_accrued_unpaid", "interest_due_unpaid", "prepaid_interest", "interest_earned_covered")
        try:
            if loan.get("interest_contract_version") != 2:
                raise HTTPException(409, "Interest contract/day-count history missing; no inferred legacy accrual")
            if loan.get("status") == "CLOSED" and not loan.get("closed_date"):
                raise HTTPException(409, "Dated closure history missing; no post-closure accrual inferred")
            close = calculate_position(loan, events, end)
            opening = calculate_position(loan, events, previous or "0001-01-01")["stats"]
            row.update({key: close["stats"][key] for key in fields})
            row.update({"history_status": "verified_source", "opening_principal": opening["principal_outstanding"],
                "opening_prepaid_interest": opening["prepaid_interest"], "opening_interest_unpaid": opening["interest_accrued_unpaid"],
                "period_interest_accrued": money(close["stats"]["interest_accrued_total"] - opening["interest_accrued_total"]),
                "accrued_not_due": money(close["stats"]["interest_accrued_unpaid"] - close["stats"]["interest_due_unpaid"]),
                "status_as_of": "CLOSED" if loan.get("closed_date") and loan["closed_date"] <= end else "OPEN"})
            schedules.extend({"source_id": loan["id"], "source_type": "loan", "loan_no": row["loan_no"], **{k: v for k, v in item.items() if k not in ("company_id", "loan_id")}}
                for item in close["schedule"] if item["period_start_date"] <= end and (not start or item["period_end_date"] >= start))
        except HTTPException as error:
            if error.status_code != 409:
                raise
            row.update({key: None for key in (*fields, "opening_principal", "opening_prepaid_interest", "opening_interest_unpaid", "period_interest_accrued", "accrued_not_due")})
            row["history_status"] = str(error.detail)
            missing.append({"source_id": loan["id"], "status": row["history_status"]})
        period_pay = [p for p in events["payments"] if inside(p["date"], start, end)]
        row["period_principal_paid"] = money(sum(p.get("allocation_principal", 0) for p in period_pay))
        row["period_interest_paid"] = money(sum(p.get("allocation_interest", 0) for p in period_pay))
        row["period_cash_paid"] = money(sum(p.get("amount_total", 0) for p in period_pay))
        row["period_draws"] = money(sum(p.get("amount", 0) for p in events["draws"] if inside(p["date"], start, end)))
        row["period_opening_introduced"] = money(sum(e["amount"] for e in loan.get("opening_events", []) if inside(e["effective_date"], start, end)))
        row["period_prior_interest_introduced"] = money(sum(e["amount"] for e in loan.get("interest_openings", []) if e["kind"] == "loan_interest_due" and inside(e["effective_date"], start, end)))
        row["period_opening_credit_introduced"] = money(sum(e["amount"] for e in loan.get("interest_openings", []) if e["kind"] == "loan_interest_credit" and inside(e["effective_date"], start, end)))
        positions.append(row)
        label = {"loan_no": row["loan_no"], "loan_name": row["loan_name"], "lender": row["lender"], "site_id": row["site_id"]}
        payments.extend({"source_id": loan["id"], "source_type": "loan", **label, **p,
            "entry": {"payment_reversal": "reversal", "interest_refund": "refund"}.get(p.get("event_type"), "payment")} for p in period_pay)
        draws.extend({"source_id": loan["id"], "source_type": "loan", **label, **p, "entry": "reversal" if p.get("amount", 0) < 0 else "drawdown"}
            for p in events["draws"] if inside(p["date"], start, end))
        if len(schedules) > 10000:
            raise HTTPException(409, "Loan schedule report exceeds the complete batch; narrow the loan/date filters")
    from register_reports import lookup
    sites = await lookup(user, "sites", [r.get("site_id") for r in positions])
    for r in positions + payments + draws:
        r["site"] = sites.get(r.get("site_id"), {}).get("name") or ""
    order = lambda r: (r["date"], r["loan_no"], r.get("created_at") or "", r.get("id") or "")  # noqa: E731
    payments.sort(key=order)
    draws.sort(key=order)
    keys = ("opening_principal", "principal_outstanding", "period_draws", "period_opening_introduced", "period_prior_interest_introduced", "period_opening_credit_introduced", "period_principal_paid", "period_interest_paid", "period_cash_paid",
        "period_interest_accrued", "interest_accrued_unpaid", "interest_due_unpaid", "accrued_not_due", "prepaid_interest")
    return report("Loan Source Positions", start, end, {**{f"verified_{k}": known_sum(positions, k) for k in keys}, "missing_history_count": len(missing)},
        basis="Value-dated native principal and interest pools. Principal/prepaid are not cost; historical closed loans retained; forecasts not summed as earned expense.",
        positions=positions, schedule=schedules, period_payments=payments, period_draws=draws,
        opening_sources=[{"source_id": e["source_id"], "source_type": "opening", "loan_id": loan["id"], **e}
            for loan in loans for e in loan.get("opening_events", []) if e["effective_date"] <= end], missing_history=missing)