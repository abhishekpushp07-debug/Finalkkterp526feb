"""Staff statement from native payroll, advance, refund and opening sources; read-only."""
from fastapi import HTTPException

from deps import db
from ledger_periods import validate_period
from financial_report_common import complete
from transaction_queries import site_scope
from access_control.salary_scope import salary_scope
from payment_sources import allocate_salary_cost, running_payout_split
from payroll_recoveries import period_end, recovery_total
from opening_adapters import salary_document
from supplier_settlement import money
from party_ledger_rows import effect, master_opening_rows, statement
from payment_tds import ledger_kind, marks, part_text, parts as payment_parts, share_tds, tds_of
from rejected_rule import counting

RECOVERY = ("salary_recovery", "salary_recovery_reversal")


def entitlement(slip):
    if "salary_entitlement" in slip:
        return money(slip["salary_entitlement"])
    return money(slip.get("net_salary", 0) + recovery_total(slip.get("deductions") or []))


def split(amount, costs, fallback, warnings, source_id):
    try:
        return [(row["site_id"], value) for row, value in allocate_salary_cost(money(amount), costs)] if costs else [(fallback, money(amount))]
    except HTTPException as error:
        warnings.append({"source_id": source_id, "reason": f"Salary source {source_id}: {error.detail}; shown at its recorded site"})
        return [(fallback, money(amount))]


def shared_rows(source_id, source_type, kind, when, ref, parts, signed, description, selected, **extra):
    rows, multi = [], len(parts) > 1
    for site, value in parts:
        if not value or (selected and site not in selected):
            continue
        row = effect(source_id, source_type, kind, when, ref, site, signed * value,
                     description + (" · site share" if multi else ""), **extra)
        if multi:
            row["row_id"] += f":{site}"
        rows.append(row)
    return rows


async def staff_sources(user, pid, end, site_ids):
    cid = user["company_id"]
    staff = await complete("salary_staff", {"company_id": cid, "masters_party_id": pid}, 50, {"_id": 0, "id": 1})
    slips = await complete("salary_slips", counting({"company_id": cid, "staff_id": {"$in": [s["id"] for s in staff]}, **salary_scope(user, site_ids)}))
    arrears = await complete("opening_balances", counting({"company_id": cid, "kind": "salary_arrears", "status": "posted",
        "staff_party_id": pid, "effective_date": {"$lte": end}, **site_scope(user, site_ids)}))
    payments = await complete("payments", counting({"company_id": cid, "party_id": pid, "payment_date": {"$lte": end}}))
    salary_ids = [p["source_salary_payment_id"] for p in payments if p.get("source_salary_payment_id")]
    payouts = {r["id"]: r for r in await complete("salary_payments", {"company_id": cid, "id": {"$in": salary_ids}})}
    advances = {a["id"]: a for a in await complete("staff_advances", {"company_id": cid, "staff_party_id": pid})}
    settlements = await complete("staff_advance_settlements", counting({"company_id": cid, "staff_party_id": pid,
        "settlement_type": {"$in": list(RECOVERY)}, "settlement_date": {"$lte": end}}))
    sites = {s["id"]: s["name"] for s in await complete("sites", {"company_id": cid}, 10000, {"_id": 0, "id": 1, "name": 1})}
    arrears = [{**salary_document(e), "reference": e.get("reference"), "created_at": e.get("created_at")} for e in arrears]
    return slips, arrears, payments, payouts, advances, settlements, sites


def _owners(value, wanted):
    return [v for v in value if v in wanted] if isinstance(value, list) else [value] if value in wanted else []


def _by(rows, field, wanted, limit, failed):
    """rows of one batch read, per party, in read order; a party over the per-party limit gets the same refusal as its own read."""
    out = {pid: [] for pid in wanted}
    for row in rows:
        for pid in _owners(row.get(field), wanted):
            out[pid].append(row)
    for pid, mine in out.items():
        if len(mine) > limit:
            failed.setdefault(pid, HTTPException(409, "Source report exceeds the complete review batch; narrow the site/date filters. No partial total returned."))
    return out


async def staff_sources_many(user, pids, end, site_ids):
    """staff_sources for many staff parties: one read per source instead of one per party. Each party gets exactly the rows its
    own staff_sources read would give (same filters, same per-party limits); a party whose own read would be refused gets that refusal."""
    cid, wanted, failed = user["company_id"], set(pids), {}
    staff_rows = await db.salary_staff.find({"company_id": cid, "masters_party_id": {"$in": list(wanted)}}, {"_id": 0, "id": 1, "masters_party_id": 1}).to_list(None)
    staff = _by(staff_rows, "masters_party_id", wanted, 50, failed)
    owner_of = {}
    for pid, rows in staff.items():
        for row in rows:
            owner_of.setdefault(row["id"], []).append(pid)
    slip_rows_all = await db.salary_slips.find(counting({"company_id": cid, "staff_id": {"$in": list(owner_of)}, **salary_scope(user, site_ids)}), {"_id": 0}).to_list(None)
    slips = {pid: [] for pid in wanted}
    for slip in slip_rows_all:
        mine = slip.get("staff_id") if isinstance(slip.get("staff_id"), list) else [slip.get("staff_id")]
        for pid in dict.fromkeys(pid for staff_id in mine for pid in owner_of.get(staff_id, [])):
            slips[pid].append(slip)
    for pid, mine in slips.items():
        if len(mine) > 10000:
            failed.setdefault(pid, HTTPException(409, "Source report exceeds the complete review batch; narrow the site/date filters. No partial total returned."))
    arrears = _by(await db.opening_balances.find(counting({"company_id": cid, "kind": "salary_arrears", "status": "posted", "staff_party_id": {"$in": list(wanted)},
                                                  "effective_date": {"$lte": end}, **site_scope(user, site_ids)}), {"_id": 0}).to_list(None),
                  "staff_party_id", wanted, 10000, failed)
    payments = _by(await db.payments.find(counting({"company_id": cid, "party_id": {"$in": list(wanted)}, "payment_date": {"$lte": end}}), {"_id": 0}).to_list(None),
                   "party_id", wanted, 10000, failed)
    salary_ids = {pid: [p["source_salary_payment_id"] for p in rows if p.get("source_salary_payment_id")] for pid, rows in payments.items()}
    every_id = list({i for ids in salary_ids.values() for i in ids})
    payout_rows = await db.salary_payments.find({"company_id": cid, "id": {"$in": every_id}}, {"_id": 0}).to_list(None) if every_id else []
    advances = _by(await db.staff_advances.find({"company_id": cid, "staff_party_id": {"$in": list(wanted)}}, {"_id": 0}).to_list(None),
                   "staff_party_id", wanted, 10000, failed)
    settlements = _by(await db.staff_advance_settlements.find(counting({"company_id": cid, "staff_party_id": {"$in": list(wanted)}, "settlement_type": {"$in": list(RECOVERY)},
                                                               "settlement_date": {"$lte": end}}), {"_id": 0}).to_list(None),
                      "staff_party_id", wanted, 10000, failed)
    sites = {s["id"]: s["name"] for s in await complete("sites", {"company_id": cid}, 10000, {"_id": 0, "id": 1, "name": 1})}
    payout_by_id = {}
    for row in payout_rows:
        payout_by_id.setdefault(row.get("id"), []).append(row)
    out = {}
    for pid in pids:
        own = [row for i in dict.fromkeys(salary_ids[pid]) for row in payout_by_id.get(i, [])]
        if len(own) > 10000:
            failed.setdefault(pid, HTTPException(409, "Source report exceeds the complete review batch; narrow the site/date filters. No partial total returned."))
        if pid in failed:
            out[pid] = failed[pid]
            continue
        out[pid] = (slips[pid], [{**salary_document(e), "reference": e.get("reference"), "created_at": e.get("created_at")} for e in arrears[pid]],
                    payments[pid], {r["id"]: r for r in own}, {a["id"]: a for a in advances[pid]}, settlements[pid], sites)
    return out


def sources_until(sources, day):
    """The same party's sources as read for an earlier end day (the dated reads are cut to that day)."""
    slips, arrears, payments, payouts, advances, settlements, sites = sources
    return (slips, [a for a in arrears if a["salary_date"] <= day], [p for p in payments if p["payment_date"] <= day], payouts, advances,
            [s for s in settlements if s["settlement_date"] <= day], sites)


def slip_rows(slips, selected, end, warnings):
    rows = []
    for slip in slips:
        when = slip.get("salary_date") or period_end(slip["month"])
        if when > end:
            continue
        value = entitlement(slip)
        opening = bool(slip.get("source_opening_balance_id"))
        parts = split(value, slip.get("site_costs"), slip.get("site_id"), warnings, slip["id"])
        deducted = money(slip.get("gross", value) - value)
        label = "Salary arrears carried forward; not new cost" if opening else (
            f"Salary {slip.get('month', '')} entitlement" + (f" (gross {slip.get('gross')} less {deducted} statutory/other deductions)" if deducted else ""))
        rows += shared_rows(slip["id"], "opening" if opening else "salary_slip", "opening_salary_arrears" if opening else "salary_due",
                            when, slip.get("reference") if opening else slip.get("month"), parts, 1, label, selected,
                            position="salary", recorded_at=slip.get("created_at"), revision=slip.get("revision"))
    return rows


def payout_parts(payments, payouts, visible, warnings):
    """Site shares of every salary payout, split on the slip's running paid total (no stray paisa once settled)."""
    by_slip = {}
    for p in payments:
        slip = visible.get(p.get("source_salary_slip_id")) if p.get("payment_type") == "staff_salary" else None
        if slip:
            costs = (payouts.get(p.get("source_salary_payment_id")) or {}).get("site_costs") or slip.get("site_costs")
            by_slip.setdefault(slip["id"], []).append({**p, "amount": money(p["amount"]), "site_costs": costs})
    parts = {}
    for slip_id, rows in by_slip.items():
        try:
            parts.update(running_payout_split(rows))
        except HTTPException as error:
            warnings.append({"source_id": slip_id, "reason": f"Salary source {slip_id}: {error.detail}; shown at its recorded site"})
            parts.update({r["id"]: [(r.get("site_id"), r["amount"])] for r in rows})
    return parts


def payment_rows(payments, payouts, visible, advances, selected, warnings):
    rows = []
    shares = payout_parts(payments, payouts, visible, warnings)
    for p in payments:
        amount, module = money(p["amount"]), p.get("source_module")
        common = dict(remarks=p.get("remarks", ""), recorded_at=p.get("created_at"))
        if p.get("payment_type") == "staff_salary" and not p.get("source_salary_slip_id"):
            warnings.append({"source_id": p["id"], "reason": f"Legacy salary payment {p.get('payment_no')} has no payroll slip link; shown at its payment site"})
        if p.get("payment_type") == "staff_salary" and p.get("source_salary_slip_id"):
            slip = visible.get(p["source_salary_slip_id"])
            if not slip:
                continue
            parts = [(site, abs(value)) for site, value in shares[p["id"]]]
            reversal = amount < 0
            tds_parts = share_tds(p, parts) if tds_of(p) else None   # Payment + TDS on a slip: the TDS line follows the site shares
            rows += shared_rows(p["id"], "payment", "salary_payment_reversal" if reversal else "salary_payment",
                                p["payment_date"], p.get("payment_no"), [(s, v) for s, v, _ in tds_parts] if tds_parts else parts, 1 if reversal else -1,
                                "Salary payout reversed; payable restored" if reversal else f"Salary paid ({'cash' if p.get('is_cash') else 'bank'})",
                                selected, position="salary", reversal_of=p.get("reversal_of") if reversal else None, **common, **marks(p))
            if tds_parts:
                rows += shared_rows(p["id"], "payment", "salary_tds_reversal" if reversal else "salary_tds", p["payment_date"], p.get("payment_no"),
                                    [(s, t) for s, _, t in tds_parts], 1 if reversal else -1, part_text(p, "tds", amount, ""), selected,
                                    position="salary", reversal_of=p.get("reversal_of") if reversal else None, **common, **marks(p))
            continue
        advance = advances.get(p.get("source_staff_advance_id"))
        site = (advance or {}).get("site_id") or p.get("site_id")
        if selected and site not in selected:
            continue
        if p.get("payment_type") == "staff_advance":
            kind, text = {"staff_advance_refund": ("advance_refund", "Advance refunded by staff; asset reduced"),
                          "staff_advance_refund_reversal": ("advance_refund_reversal", "Advance refund reversed; asset restored")
                          }.get(module, ("advance", "Advance paid; staff asset, not salary cost"))
            if not advance:
                warnings.append({"source_id": p["id"], "reason": f"Legacy advance payment {p.get('payment_no')} has no linked advance record; recovery history unavailable"})
            rows.append(effect(p["id"], "payment", kind, p["payment_date"], p.get("payment_no"), site, -amount, text,
                               position="advance", reversal_of=p.get("reverses_payment_id"), **common))
        else:
            salary = p.get("payment_type") == "staff_salary"
            for part, value in payment_parts(p):
                kind = ("salary_payment_reversal" if value < 0 else "salary_payment") if salary and part == "payment" else ledger_kind(part, value)
                rows.append(effect(p["id"], "payment", kind, p["payment_date"], p.get("payment_no"), site, -value,
                                   part_text(p, part, value, "Legacy salary payment" if salary else "Payment contra" if value < 0 else "Other payment to staff"),
                                   position="salary" if salary else "other", reversal_of=p.get("source_payment_id") if value < 0 else None, **common, **marks(p)))
    return rows


def advance_rows(advances, settlements, visible, selected, end, warnings):
    rows = []
    for advance in advances.values():
        if selected and advance.get("site_id") not in selected or advance["advance_date"] > end:
            continue
        if advance.get("financial_contract_version") != 2:
            warnings.append({"source_id": advance["id"], "reason": f"Legacy advance {advance.get('advance_no')}: settlement history unavailable"})
        if advance.get("source_opening_balance_id") and not advance.get("source_payment_id"):
            rows.append(effect(advance["source_opening_balance_id"], "opening", "opening_staff_advance", advance["advance_date"],
                               advance.get("advance_no"), advance["site_id"], -advance["amount"],
                               "Staff advance carried forward; asset, not cash", position="advance", recorded_at=advance.get("created_at")))
    by_slip = {}
    for s in sorted(settlements, key=lambda r: (r["settlement_date"], str(r.get("created_at", "")), r["id"])):
        reversal = s["settlement_type"].endswith("_reversal")
        advance = advances.get(s["advance_id"]) or {}
        if not (selected and advance.get("site_id") not in selected):
            row = effect(s["advance_id"], "staff_advance", "advance_recovery_reversal" if reversal else "advance_recovery",
                         s["settlement_date"], advance.get("advance_no"), advance.get("site_id"), s["amount"],
                         "Recovery reversed; advance restored" if reversal else "Advance recovered through salary; no cash",
                         position="advance", event_id=s["id"], recorded_at=s.get("created_at"))
            row["row_id"] = f"advance_recovery:{s['id']}"
            rows.append(row)
        slip = visible.get(s.get("salary_slip_id"))
        if not slip:
            continue
        before = by_slip.get(slip["id"], 0)
        after = by_slip[slip["id"]] = money(before + s["amount"])
        base = entitlement(slip)
        old = dict(split(base - before, slip.get("site_costs"), slip.get("site_id"), warnings, slip["id"]))
        new = dict(split(base - after, slip.get("site_costs"), slip.get("site_id"), warnings, slip["id"]))
        parts = [(site, money(old[site] - new[site])) for site in old]
        for row in shared_rows(slip["id"], "salary_slip", "salary_recovery_reversal" if reversal else "salary_recovery",
                               s["settlement_date"], slip.get("month"), parts, -1,
                               "Recovery reversed; salary payable restored" if reversal else "Salary withheld to recover advance",
                               selected, position="salary", event_id=s["id"], recorded_at=s.get("created_at")):
            row["row_id"] = row["row_id"].replace(f"salary_slip:{slip['id']}", f"recovery:{s['id']}")
            rows.append(row)
    return rows


async def staff_ledger(user, party, date_from=None, date_to=None, site_ids=None, *, limit=500, page=1, newest=False):
    validate_period(date_from, date_to)
    sources = await staff_sources(user, party["id"], date_to or "9999-12-31", site_ids)
    return staff_statement(user, party, date_from, date_to, site_ids, sources, limit=limit, page=page, newest=newest)


def staff_statement(user, party, date_from, date_to, site_ids, sources, *, limit=500, page=1, newest=False):
    """The staff statement from already read sources (staff_sources / staff_sources_many for the same end day)."""
    validate_period(date_from, date_to)
    end = date_to or "9999-12-31"
    scope = site_scope(user, site_ids)
    selected = scope.get("site_id", {}).get("$in", [])
    slips, arrears, payments, payouts, advances, settlements, sites = sources
    rows, carry, warnings = master_opening_rows(party, selected)
    for row in rows:
        row["position"] = "other"
    visible = {s["id"]: s for s in slips + arrears}
    rows += slip_rows(slips + arrears, selected, end, warnings)
    rows += payment_rows(payments, payouts, visible, advances, selected, warnings)
    rows += advance_rows(advances, settlements, visible, selected, end, warnings)
    upto = [r for r in rows if r["date"] <= end]
    inside = [r for r in upto if not date_from or r["date"] >= date_from]
    position = lambda name: money(sum(r["debit"] - r["credit"] for r in upto if r.get("position") == name))
    flow = lambda kinds, sign=1: money(sum(sign * (r["debit"] - r["credit"]) for r in inside if r["type"] in kinds))
    extra = {"salary_payable": position("salary"), "advance_outstanding": money(-position("advance")),
             "other_balance": money(position("other") + carry),
             "salary_entitled": flow({"salary_due", "opening_salary_arrears"}),
             "salary_recovered_net": flow({"salary_recovery", "salary_recovery_reversal"}, -1),
             "salary_paid_net": flow({"salary_payment", "salary_payment_reversal", "salary_tds", "salary_tds_reversal"}, -1),
             "advance_paid": flow({"advance", "opening_staff_advance"}, -1),
             "advance_refunded_net": flow({"advance_refund", "advance_refund_reversal"}),
             "advance_recovered_net": flow({"advance_recovery", "advance_recovery_reversal"})}
    unique = {(w["source_id"], w["reason"]): w for w in warnings}
    result = statement(party, rows, sites, date_from, date_to, selected, carry=carry, warnings=list(unique.values()),
                       limit=limit, page=page, extra=extra, newest=newest)
    result["basis"] = ("Positive balance is salary payable to staff; negative is an advance the staff owes. "
                       "Entitlement is before advance recovery; recovery reduces both salary payable and the advance asset; "
                       "statutory deductions and employer cost are excluded.")
    return result
