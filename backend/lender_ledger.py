"""Lender statement: native principal, engine-dated interest, openings and cash; read-only."""
import asyncio
import copy
import json
from datetime import date, timedelta

from fastapi import HTTPException

from ledger_periods import validate_period
from loan_calculations import ist_today
from financial_report_common import complete
from transaction_queries import site_scope
from loan_positions import calculate_position
from supplier_settlement import money
from party_ledger_rows import effect, master_opening_rows, statement
from rejected_rule import counting

EVENTS = (("loan_disbursements_v2", "draws", "date"), ("loan_payments_v2", "payments", "date"),
          ("loan_rate_events", "rates", "effective_date"), ("loan_interest_overrides", "overrides", "effective_date"),
          ("loan_schedule_v2", "schedules", "period_start_date"))


async def loan_sources(cid, loans):
    result = {l["id"]: {key: [] for _, key, _ in EVENTS} for l in loans}
    if not result:   # no loans: nothing to read (each read would ask for loan_id in [])
        return result
    query = {"company_id": cid, "loan_id": {"$in": list(result)}}
    from rejected_rule import counting_for
    fetched = await asyncio.gather(*(complete(collection, counting_for(collection, query)) for collection, _, _ in EVENTS))
    for (collection, key, field), rows in zip(EVENTS, fetched):
        rows.sort(key=lambda r: (r.get(field, ""), str(r.get("created_at", "")), r.get("id", "")))
        for row in rows:
            result[row["loan_id"]][key].append(row)
    return result


def row(source_id, source_type, kind, when, ref, site, signed, text, loan, principal=0, interest=0, **extra):
    item = effect(source_id, source_type, kind, when, ref, site, signed, text, loan_id=loan["id"],
                  principal_effect=money(principal), interest_effect=money(interest), **extra)
    return item


def principal_rows(loan, src, as_of):
    site, ref, rows = loan.get("site_id"), loan.get("loan_no"), []
    if loan.get("principal_basis") == "opening_balance":
        events = loan.get("opening_events") or [{"source_id": None, "effective_date": loan["start_date"], "amount": loan["principal_amount"]}]
        for e in events:
            rows.append(row(e["source_id"] or loan["id"], "opening" if e["source_id"] else "loan", "opening_loan_principal",
                            e["effective_date"], ref, site, e["amount"], "Loan principal carried forward; no cash received", loan, principal=e["amount"]))
    elif loan.get("interest_contract_version") != 2 and not src["draws"]:
        rows.append(row(loan["id"], "loan", "loan_drawdown", loan["start_date"], ref, site, loan["principal_amount"],
                        "Legacy loan principal at start date (no drawdown record)", loan, principal=loan["principal_amount"]))
    for d in src["draws"]:
        reversal = money(d["amount"]) < 0
        item = row(loan["id"], "loan", "loan_drawdown_reversal" if reversal else "loan_drawdown", d["date"], ref, site, d["amount"],
                   ("Drawdown reversed; principal returned" if reversal else "Loan principal received")
                   + (" (cash, Factory wallet)" if d.get("is_cash") else ""), loan,
                   principal=d["amount"], remarks=d.get("remarks", ""), recorded_at=d.get("created_at"), event_id=d["id"])
        item["row_id"] = f"draw:{d['id']}"
        rows.append(item)
    return [r for r in rows if r["date"] <= as_of]


def interest_rows(loan, src, as_of, previous, date_from):
    site, ref, rows = loan.get("site_id"), loan.get("loan_no"), []
    end = calculate_position(loan, src, as_of)
    prior = {r["id"]: r["interest_accrued"] for r in calculate_position(loan, src, previous)["schedule"]} if previous else {}
    for period in end["schedule"]:
        label = f"{period['period_start_date']} → {period['period_end_date']}"
        parts = [(min(period["period_end_date"], previous), prior.get(period["id"], 0), "prior")] if previous else []
        parts.append((max(min(period["period_end_date"], as_of), date_from or ""), money(period["interest_accrued"] - prior.get(period["id"], 0)), "period"))
        for when, amount, part in parts:
            if not money(amount):
                continue
            text = (f"Interest adjustment {label} (dated override)" if part == "period" and date_from and period["period_end_date"] < date_from
                    else f"Interest accrued {label}" + ("; not yet due" if period["due_date"] > when else ""))
            item = row(loan["id"], "loan", "interest_accrual", when, ref, site, amount, text, loan, interest=amount, period_id=period["id"])
            item["row_id"] = f"interest:{loan['id']}:{period['period_start_date']}:{part}"
            rows.append(item)
    for e in loan.get("interest_openings", []):
        due = e["kind"] == "loan_interest_due"
        signed = e["amount"] if due else -e["amount"]
        rows.append(row(e["source_id"], "opening", "opening_" + e["kind"], e["effective_date"], ref, site, signed,
                        "Prior accrued interest carried forward; not new cost" if due else "Prepaid interest credit carried forward; not cash",
                        loan, interest=signed))
    return [r for r in rows if r["date"] <= as_of], end["stats"]


def cash_rows(loan, src, as_of):
    site, ref, rows = loan.get("site_id"), loan.get("loan_no"), []
    by_id = {p["id"]: p for p in src["payments"]}
    for p in src["payments"]:
        if p["date"] > as_of:
            continue
        kind = {"payment_reversal": "loan_payment_reversal", "interest_refund": "loan_interest_refund"}.get(p.get("event_type"), "loan_payment")
        text = {"loan_payment": "Repayment", "loan_payment_reversal": "Repayment reversed", "loan_interest_refund": "Prepaid interest refunded by lender"}[kind]
        original = by_id.get(p.get("reverses_payment_id")) or {}
        item = row(p.get("source_payment_id") or loan["id"], "payment" if p.get("source_payment_id") else "loan", kind, p["date"], ref, site,
                   -p["amount_total"], f"{text}: principal {money(p.get('allocation_principal', 0)):.2f} · interest {money(p.get('allocation_interest', 0)):.2f}",
                   loan, principal=-p.get("allocation_principal", 0), interest=-p.get("allocation_interest", 0),
                   reversal_of=original.get("source_payment_id"), remarks=p.get("remarks", ""), recorded_at=p.get("created_at"), event_id=p["id"])
        item["row_id"] = f"loan_cash:{p['id']}"
        rows.append(item)
    return rows


def legacy_interest(loan, src, as_of):
    rows = []
    for s in src["schedules"]:
        if s.get("due_date", s["period_end_date"]) <= as_of and money(s.get("interest_due_final", 0)):
            item = row(loan["id"], "loan", "interest_accrual", s["period_end_date"], loan.get("loan_no"), loan.get("site_id"),
                       s["interest_due_final"], "Legacy recorded schedule interest; not a verified dated contract", loan, interest=s["interest_due_final"])
            item["row_id"] = f"legacy_interest:{s['id']}"
            rows.append(item)
    return rows


async def read_site_names(cid):
    return {s["id"]: s["name"] for s in await complete("sites", {"company_id": cid}, 10000, {"_id": 0, "id": 1, "name": 1})}


async def site_names(cid):
    """Site id -> name, read once per request (a dues report asks for every lender at once; sites do not change mid-read)."""
    from business_commands.context import request_context
    context, key = request_context.get(), f"lender_site_names:{cid}"
    if context is None:
        return await read_site_names(cid)
    if key not in context:   # the first asker reads; lenders asked at the same moment wait for that same read
        context[key] = asyncio.ensure_future(read_site_names(cid))
    return await context[key]


async def read_lender_loans(cid, party_id, scope):
    loans = await complete("loans_v2", {"company_id": cid, "lender_party_id": party_id, **scope}, 1000)
    return loans, await loan_sources(cid, loans)


async def lender_loans(cid, party_id, scope):
    """A lender's loans and their dated events, read once per GET (a statement for the period and one up to its start
    ask for the same rows); every asker gets its own copy."""
    from business_commands.context import request_context
    context = request_context.get()
    if context is None or context.get("method") != "GET" or "read_revision" not in context:
        return await read_lender_loans(cid, party_id, scope)
    memo = context.setdefault("lender_loans_memo", {})
    key = (cid, party_id, json.dumps(scope, sort_keys=True, default=str))
    if key not in memo:
        memo[key] = asyncio.ensure_future(read_lender_loans(cid, party_id, scope))
    return copy.deepcopy(await asyncio.shield(memo[key]))


async def lender_ledger(user, party, date_from=None, date_to=None, site_ids=None, *, limit=500, page=1, newest=False):
    validate_period(date_from, date_to)
    cid = user["company_id"]
    scope = site_scope(user, site_ids)
    selected = scope.get("site_id", {}).get("$in", [])
    # Loans, other payments and site names do not depend on each other: one concurrent round trip.
    (loans, src), payments, sites = await asyncio.gather(
        lender_loans(cid, party["id"], scope),
        complete("payments", counting({"company_id": cid, "party_id": party["id"], "source_loan_payment_id": {"$exists": False}, **scope})),
        site_names(cid))
    latest = [d for l in loans for d in [l["start_date"], *[e.get("date") or e.get("effective_date") or "" for k in ("draws", "payments", "rates", "overrides") for e in src[l["id"]][k]],
                                          *[e["effective_date"] for e in l.get("opening_events", []) + l.get("interest_openings", [])]]]
    as_of = date_to or max([ist_today().isoformat(), *latest, *[p["payment_date"] for p in payments]])
    previous = (date.fromisoformat(date_from) - timedelta(days=1)).isoformat() if date_from else None
    rows, carry, warnings = master_opening_rows(party, selected)
    checks = []
    for loan in sorted(loans, key=lambda l: (l["start_date"], l.get("loan_no", ""))):
        events = src[loan["id"]]
        loan_rows = principal_rows(loan, events, as_of) + cash_rows(loan, events, as_of)
        if loan.get("interest_contract_version") == 2:
            try:
                if str(loan.get("status", "")).lower() == "closed" and not loan.get("closed_date"):
                    raise HTTPException(409, "Dated closure history missing")
                accrued, stats = interest_rows(loan, events, as_of, previous, date_from)
            except HTTPException as error:
                if error.status_code != 409:
                    raise
                warnings.append({"source_id": loan["id"], "reason": f"Loan {loan.get('loan_no')}: {error.detail}; interest not shown"})
                accrued, stats = [], None
            loan_rows += accrued
            if stats:
                engine = money(stats["principal_outstanding"] + stats["interest_accrued_unpaid"] - stats["prepaid_interest"])
                ledger = money(sum(r["debit"] - r["credit"] for r in loan_rows))
                checks.append({"loan_id": loan["id"], "loan_no": loan.get("loan_no"), "principal_outstanding": stats["principal_outstanding"],
                               "interest_accrued_unpaid": stats["interest_accrued_unpaid"], "prepaid_interest": stats["prepaid_interest"],
                               "engine_balance": engine, "ledger_balance": ledger, "difference": money(ledger - engine)})
                if money(ledger - engine):
                    warnings.append({"source_id": loan["id"], "reason": f"Loan {loan.get('loan_no')} ledger differs from the loan engine by {money(ledger - engine):.2f}"})
        else:
            loan_rows += legacy_interest(loan, events, as_of)
            warnings.append({"source_id": loan["id"], "reason": f"Legacy loan {loan.get('loan_no')}: interest uses recorded schedule amounts, not a verified dated contract"})
        rows += loan_rows
    from payment_tds import ledger_kind, marks, part_text, parts as payment_parts
    for p in payments:
        for part, amount in payment_parts(p):
            rows.append(effect(p["id"], "payment", ledger_kind(part, amount), p["payment_date"], p.get("payment_no"),
                               p.get("site_id"), -amount, part_text(p, part, amount, "Payment contra" if amount < 0 else "Other payment to lender"),
                               principal_effect=0, interest_effect=0, reversal_of=p.get("source_payment_id") if amount < 0 else None,
                               remarks=p.get("remarks", ""), recorded_at=p.get("created_at"), **marks(p)))
    upto = [r for r in rows if r["date"] <= as_of]
    inside = [r for r in upto if not date_from or r["date"] >= date_from]
    total = lambda items, key, kinds=None: money(sum(r.get(key, 0) for r in items if kinds is None or r["type"] in kinds))
    extra = {"interest_accrued_to": as_of, "principal_outstanding": total(upto, "principal_effect"),
             "interest_payable_net": total(upto, "interest_effect"),
             "interest_accrued_unpaid": money(sum(c["interest_accrued_unpaid"] for c in checks)),
             "prepaid_interest": money(sum(c["prepaid_interest"] for c in checks)),
             "principal_received": total(inside, "principal_effect", {"loan_drawdown", "loan_drawdown_reversal", "opening_loan_principal"}),
             "principal_repaid_net": money(-total(inside, "principal_effect", {"loan_payment", "loan_payment_reversal"})),
             "interest_accrued": total(inside, "interest_effect", {"interest_accrual"}),
             "interest_paid_net": money(-total(inside, "interest_effect", {"loan_payment", "loan_payment_reversal", "loan_interest_refund"})),
             "other_balance": money(carry + sum(r["debit"] - r["credit"] for r in upto if r.get("loan_id") is None)),
             "loan_positions": checks}
    unique = {(w["source_id"], w["reason"]): w for w in warnings}
    result = statement(party, rows, sites, date_from, as_of if date_to else None, selected, carry=carry,
                       warnings=list(unique.values()), limit=limit, page=page, extra=extra, newest=newest)
    result["basis"] = ("Positive balance is owed to the lender: principal plus earned unpaid interest less prepaid interest. "
                       "Interest is value-dated by the loan engine and recognised at each period end (or the statement date); principal is not cost.")
    return result
