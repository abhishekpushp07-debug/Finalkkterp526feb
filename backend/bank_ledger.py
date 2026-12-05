"""Bank balances from posted cash sources, without double-counting module mirrors."""
import asyncio
from collections import defaultdict

from deps import db
from datetime import date, timedelta
from opening_contracts import opening_signed
from rejected_rule import counting_for


def exclude_mirrored(source_field):
    """Leave out a row whose money already stands in payments (its mirror, or the payment it came from): two indexed joins."""
    def join(local, foreign, name):
        return {"$lookup": {"from": "payments", "localField": local, "foreignField": foreign, "let": {"company": "$company_id"},
            "pipeline": [{"$match": {foreign: {"$type": "string"}, "$expr": {"$eq": ["$company_id", "$$company"]}}},
                         {"$limit": 1}, {"$project": {"_id": 0, "id": 1}}], "as": name}}
    return [join("id", source_field, "_mirror"), join("source_payment_id", "id", "_mirror_main"),
            {"$match": {"_mirror": {"$eq": []}, "_mirror_main": {"$eq": []}}}, {"$unset": "_mirror_main"}]


async def source_totals(collection, cid, banks, date_field, amount_field, direction,
                        date_from, date_to, *, filters=None, stages=None):
    query = counting_for(collection, {"company_id": cid, "is_deleted": {"$ne": True}, **(filters or {})})
    if date_to:
        query[date_field] = {"$lte": date_to}
    pipeline = [{"$match": query}, *(stages or []),
                {"$match": {"bank_account_id": {"$in": banks}}}]
    prior = {"$lt": [f"${date_field}", date_from]} if date_from else False
    value = {"$ifNull": [f"${amount_field}", 0]}
    side = {"$cond": [{"$lt": [value, 0]}, "credit" if direction == "debit" else "debit", direction]}
    magnitude = {"$abs": value}
    pipeline += [{"$group": {"_id": {"bank": "$bank_account_id", "direction": side},
        "before": {"$sum": {"$cond": [prior, magnitude, 0]}},
        "during": {"$sum": {"$cond": [prior, 0, magnitude]}},
        "count": {"$sum": {"$cond": [prior, 0, 1]}}}},
        {"$project": {"_id": 0, "bank_id": "$_id.bank", "direction": "$_id.direction", "before": 1, "during": 1, "count": 1}}]
    results = await db[collection].aggregate(pipeline, maxTimeMS=30000).to_list(None)
    return collection, direction, results


def bank_specs(company_id, site_ids=None):
    """Every posted bank-cash source: (collection, date field, amount field, direction, filters, stages)."""
    # A BG charge belongs to its explicitly linked issuing FD bank unless an
    # explicit bank_account_id is present on the charge itself.
    bg_bank = [
        {"$lookup": {"from": "bg_master", "localField": "bg_id", "foreignField": "id", "as": "_bg"}},
        {"$unwind": "$_bg"}, {"$match": {"_bg.company_id": company_id}},
        {"$set": {"bank_account_id": {"$ifNull": ["$bank_account_id", "$_bg.bank_account_id"]}}},
    ]
    specs = [
        ("payments", "payment_date", "amount", "debit", {"is_cash": {"$ne": True}}, []),
        ("govt_receipts", "receipt_date", "net_amount", "credit", {}, []),
        ("loan_disbursements_v2", "date", "amount", "credit", {}, []),
        ("fd_master", "start_date", "principal_amount", "debit", {"funding_basis": {"$nin": ["record_only", "opening_balance"]}}, []),
        ("fd_cash_movements", "movement_date", "amount", "credit", {}, []),
        ("bill_withholding_remittances", "remittance_date", "amount", "debit", {}, []),
        ("salary_tds_deposits", "deposit_date", "amount", "debit", {}, []),  # a cancel is its own minus entry: money back in the bank
        ("bg_charges", "charge_date", "total_amount", "debit", {}, bg_bank),
        ("p2_receipts", "receipt_date", "amount_received", "credit", {"mode": {"$ne": "cash"}}, []),
        ("other_income", "income_date", "bank_amount", "credit", {"auto_source": {"$ne": "fd_interest"}}, []),
        ("expenses", "expense_date", "amount", "debit", {"is_cash": {"$ne": True}, "salary_payment_id": {"$exists": False}}, exclude_mirrored("source_expense_id")),
        ("salary_payments", "payment_date", "amount", "debit", {"payment_mode": {"$ne": "cash"}}, exclude_mirrored("source_salary_payment_id")),
        ("loan_payments_v2", "date", "amount_total", "debit", {}, exclude_mirrored("source_loan_payment_id")),
    ]
    if site_ids:
        from access_control.report_reader import report_reader
        reader = report_reader(db, {"company_id": company_id, "assigned_site_ids": site_ids}, ",".join(site_ids))
        specs = [(collection, field, amount, direction, filters,
                  reader[collection].prefix() + stages)
                 for collection, field, amount, direction, filters, stages in specs]
    return specs


async def bank_book(company_id, bank_account_id=None, date_from=None, date_to=None):
    from bank_read_cache import cached_bank_book
    return await cached_bank_book(
        company_id, bank_account_id, date_from, date_to,
        lambda: _compute_bank_book(company_id, bank_account_id, date_from, date_to),
    )


async def _compute_bank_book(company_id, bank_account_id=None, date_from=None, date_to=None, *, site_ids=None):
    query = {"company_id": company_id}
    if bank_account_id:
        query["id"] = bank_account_id
    banks = await db.bank_accounts.find(query, {"_id": 0}).to_list(None)
    ids = [bank["id"] for bank in banks]
    if not ids:
        return {"banks": [], "total_balance": 0,
                "basis": "site_allocated_movements_not_bank_balance" if site_ids else "posted_bank_cash",
                "site_ids": site_ids or [], "excludes": ["company_bank_opening", "other_sites", "unallocated_sources"] if site_ids else []}
    specs = bank_specs(company_id, site_ids)
    grouped = await asyncio.gather(*[
        source_totals(collection, company_id, ids, field, amount, direction, date_from, date_to,
                      filters=filters, stages=stages)
        for collection, field, amount, direction, filters, stages in specs])
    totals = defaultdict(lambda: {"before_debit": 0, "before_credit": 0, "debit": 0, "credit": 0, "count": 0, "sources": {}})
    for source, direction, rows in grouped:
        for row in rows:
            target = totals[row["bank_id"]]
            actual_direction = row["direction"]
            target["before_" + actual_direction] += row["before"]
            target[actual_direction] += row["during"]
            target["count"] += row["count"]
            source_total = target["sources"].setdefault(source, {"transactions": 0})
            source_total[actual_direction] = round(source_total.get(actual_direction, 0) + row["during"], 2)
            source_total["transactions"] += row["count"]
    results = []
    for bank in banks:
        total = totals[bank["id"]]
        if site_ids and not total["count"] and not total["before_credit"] and not total["before_debit"]:
            continue
        previous = (date.fromisoformat(date_from) - timedelta(days=1)).isoformat() if date_from else date_to
        initial = 0 if site_ids else opening_signed(bank, previous)
        introduced = 0 if site_ids else opening_signed(bank, date_to) - initial
        opening = initial + total["before_credit"] - total["before_debit"]
        closing = opening + introduced + total["credit"] - total["debit"]
        results.append({"bank_id": bank["id"], "bank_name": bank.get("bank_name", bank.get("name", "")),
                        "account_status": bank.get("status", "unknown"),
                        "balance_history_status": "inactive_balance_requires_review" if bank.get("status") == "inactive" and round(closing, 2) else "posted_sources",
                        "account_no": "" if site_ids else bank.get("account_no", bank.get("account_number", "")),
                        "opening_balance": round(opening, 2), "opening_introduced": round(introduced, 2), "total_debit": round(total["debit"], 2),
                        "total_credit": round(total["credit"], 2), "closing_balance": round(closing, 2),
                        "transactions": total["count"], "source_totals": total["sources"]})
    return {"banks": results, "total_balance": round(sum(bank["closing_balance"] for bank in results), 2),
            "basis": "site_allocated_movements_not_bank_balance" if site_ids else "posted_bank_cash",
            "site_ids": site_ids or [],
            "excludes": ["unreceived_fd_interest", "bg_lien", "unsettled_commission_accrual"] + (["company_bank_opening", "other_sites", "unallocated_sources"] if site_ids else [])}