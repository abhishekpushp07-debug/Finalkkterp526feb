"""Dated funded FD assets, guarantee exposure and uniquely counted collateral."""
import asyncio
from datetime import date
from fastapi import HTTPException

from financial_report_common import complete, scoped, group, period_bounds, inside, known_sum, report
from supplier_settlement import money
from rejected_rule import counting, counts


def bg_status(bg, cutoff):
    closed = bg.get("closed_date") or bg.get("close_date") or (bg.get("closed_at") or "")[:10]
    if bg.get("issue_date", "9999-12-31") > cutoff:
        return "NOT_ISSUED"
    if closed and closed <= cutoff:
        return "CLOSED"
    if bg.get("status") not in ("ACTIVE", None) and not closed:
        return "MISSING_CLOSE_DATE"
    return "ACTIVE"


def dated_lien(bg, events, cutoff):
    if bg_status(bg, cutoff) in ("CLOSED", "NOT_ISSUED"):
        return 0
    if bg_status(bg, cutoff) == "MISSING_CLOSE_DATE":
        return None
    ordered = sorted(events, key=lambda e: (e["date"], e.get("created_at", ""), e["id"]))
    value = ordered[0].get("previous_lien") if ordered else bg.get("lien_amount")
    for event in ordered:
        if event["date"] <= cutoff:
            value = event["lien_amount"]
    return money(value) if value is not None else None


def charge_summary(rows):
    return {"period_commission": money(sum(r["charge_amount"] for r in rows if r["type"].casefold() == "commission")),
        "period_other_charges": money(sum(r["charge_amount"] for r in rows if r["type"].casefold() != "commission")),
        "period_gst": known_sum(rows, "gst_amount"), "period_total_charges": known_sum(rows, "total_amount")}


async def instrument_report(user, kind="fd_summary", start=None, end=None, site_ids=None, *, statuses=None, keyword=None, minimum=None, maximum=None, purposes=None):
    end, previous = period_bounds(start, end)
    if minimum is not None and maximum is not None and minimum > maximum:
        raise HTTPException(400, "Minimum amount cannot exceed maximum amount")
    scope = scoped(user, site_ids)
    fds, bgs = await asyncio.gather(
        complete("fd_master", counting({**scope, "start_date": {"$lte": end}})),
        complete("bg_master", {**scope, "issue_date": {"$lte": end}}))
    fd_map, bg_map = {f["id"]: f for f in fds}, {b["id"]: b for b in bgs}
    movement_rows, charges, collateral_bgs, liens = await asyncio.gather(
        complete("fd_cash_movements", counting({"company_id": user["company_id"], "fd_id": {"$in": list(fd_map)}, "movement_date": {"$lte": end}})),
        complete("bg_charges", counting({"company_id": user["company_id"], "bg_id": {"$in": list(bg_map)}, "charge_date": {"$lte": end}})),
        # Not returned: restricted collateral relationships must prevent a false free balance.
        complete("bg_master", counting({"company_id": user["company_id"], "linked_fd_id": {"$in": list(fd_map)}, "issue_date": {"$lte": end}})),
        complete("bg_lien_events", {"company_id": user["company_id"], "bg_id": {"$in": list(bg_map)}}))
    moves_by_fd, liens_by_bg, linked = group(movement_rows, "fd_id"), group(liens, "bg_id"), group(collateral_bgs, "linked_fd_id")
    fd_positions, bg_positions, links, missing, rejected_bgs = [], [], [], [], []
    for fd in fds:
        moves = moves_by_fd[fd["id"]]
        cash = [m for m in moves if inside(m["movement_date"], start, end)]
        released = money(sum(m.get("principal_returned", 0) for m in moves))
        basis = fd.get("funding_basis")
        from opening_contracts import carried_fd_principal
        funded = carried_fd_principal(fd, end) if basis in ("funded", "opening_balance", "record_only") else None
        remaining = money(funded - released) if funded is not None else None
        restricted = [b for b in linked[fd["id"]] if b["id"] not in bg_map and bg_status(b, end) != "CLOSED"]
        visible_liens = [dated_lien(b, liens_by_bg[b["id"]], end) for b in linked[fd["id"]] if b["id"] in bg_map]
        held = None if restricted or any(x is None for x in visible_liens) else money(sum(visible_liens))
        if remaining is None or held is None:
            missing.append({"source_id": fd["id"], "status": "Funding history or collateral coverage unavailable in this scope"})
        opening = (money(carried_fd_principal(fd, previous) - sum(m.get("principal_returned", 0) for m in moves if m["movement_date"] <= previous))
            if previous and fd["start_date"] <= previous and basis in ("funded", "opening_balance") else 0 if basis in ("funded", "opening_balance", "record_only") else None)
        row = {"source_id": fd["id"], "source_type": "fd", "fd_no": fd.get("fd_number", ""), "site_id": fd.get("site_id"),
            "bank": fd.get("bank_name", ""), "start_date": fd["start_date"], "maturity_date": fd.get("maturity_date"),
            "days_to_maturity": (date.fromisoformat(fd["maturity_date"]) - date.fromisoformat(end)).days
                if fd.get("maturity_date") and not (fd.get("close_date") and fd["close_date"] <= end) else None,
            "funding_basis": basis or "missing", "recorded_principal": money(fd["principal_amount"]),
            "opening_funded_principal": opening, "funded_principal_remaining": remaining, "held_lien": held,
            "withdrawable_principal": money(max(0, remaining - held)) if remaining is not None and held is not None else None,
            "period_funding": funded if basis != "opening_balance" and inside(fd["start_date"], start, end) else 0,
            "period_opening_introduced": money(sum(e["amount"] for e in fd.get("opening_events", []) if inside(e["effective_date"], start, end))) if basis == "opening_balance" else 0,
            "period_principal_released": money(sum(m.get("principal_returned", 0) for m in cash)),
            "period_cash_received": money(sum(m.get("amount", 0) for m in cash)),
            "period_interest_received": money(sum(m.get("interest_received", 0) for m in cash)),
            "period_principal_loss": money(sum(m.get("principal_loss", 0) for m in cash)),
            "status_as_of": "CLOSED" if fd.get("close_date") and fd["close_date"] <= end else "OPEN"}
        if fd.get("status") == "CLOSED" and not fd.get("close_date"):
            row["status_as_of"] = "MISSING_CLOSE_DATE"
            missing.append({"source_id": fd["id"], "status": "Dated FD closure history missing; recorded cash/principal retained"})
        fd_positions.append(row)
    for bg in bgs:
        status = bg_status(bg, end)
        if not counts(bg):   # no exposure, no lien; its charges are kept below
            rejected_bgs.append({"source_id": bg["id"], "source_type": "bg", "bg_no": bg.get("bg_number", ""), "bank": "", "recorded_amount": money(bg["bg_amount"]),
                                 "status_as_of": status, "purpose_id": bg.get("purpose_id"), "expiry_date": bg.get("expiry_date")})
            continue
        held = dated_lien(bg, liens_by_bg[bg["id"]], end) if bg.get("linked_fd_id") else 0
        row = {"source_id": bg["id"], "source_type": "bg", "bg_no": bg.get("bg_number", ""), "site_id": bg.get("site_id"),
            "issue_date": bg["issue_date"], "expiry_date": bg.get("expiry_date"), "status_as_of": status,
            "recorded_amount": money(bg["bg_amount"]), "active_exposure": money(bg["bg_amount"]) if status == "ACTIVE" else 0 if status == "CLOSED" else None,
            "held_lien": held, "linked_fd_id": bg.get("linked_fd_id"), "purpose_id": bg.get("purpose_id"), "purpose": bg.get("purpose_name") or "—"}
        bg_positions.append(row)
        if bg.get("linked_fd_id"):
            linked_fd = next((r for r in fd_positions if r["source_id"] == bg["linked_fd_id"]), None)
            links.append({**row, "fd_no": linked_fd["fd_no"] if linked_fd else "Unavailable in this scope",
                "fd_principal_remaining": linked_fd["funded_principal_remaining"] if linked_fd else None})
            if linked_fd is None:
                missing.append({"source_id": bg["id"], "status": "Linked collateral source unavailable in the authorized selected scope"})
        if held is None or status == "MISSING_CLOSE_DATE":
            missing.append({"source_id": bg["id"], "status": "Dated guarantee/collateral history missing"})
    chosen = {p.strip() for p in (purposes or "").split(",") if p.strip()}

    def matches(row):
        if chosen and row.get("source_type") == "bg" and (row.get("purpose_id") or "none") not in chosen:
            return False
        if keyword and keyword.casefold() not in " ".join(str(row.get(k, "")) for k in ("source_id", "fd_no", "bg_no", "bank")).casefold():
            return False
        nominal = row.get("recorded_principal", row.get("recorded_amount", 0))
        if minimum is not None and nominal < minimum or maximum is not None and nominal > maximum:
            return False
        if statuses and statuses.lower() != "all" and not row["status_as_of"].startswith("MISSING"):
            selected = {s.strip().upper() for s in statuses.split(",")}
            state = "ACTIVE" if row["status_as_of"] == "OPEN" else row["status_as_of"]
            alternatives = {state}
            if state == "ACTIVE" and (row.get("maturity_date") or "9999-12-31") <= end:
                alternatives.add("MATURED")
            if state == "ACTIVE" and (row.get("expiry_date") or "9999-12-31") <= end:
                alternatives.add("EXPIRED")
            if not selected.intersection(alternatives):
                return False
        return True
    fd_positions = [r for r in fd_positions if matches(r)]
    bg_positions = [r for r in bg_positions if matches(r)]
    links = [r for r in links if matches(r)]
    visible_bg_ids = {r["source_id"] for r in bg_positions + [r for r in rejected_bgs if matches(r)]}
    period_charges = [c for c in charges if c["bg_id"] in visible_bg_ids and inside(c["charge_date"], start, end)]
    charge_rows = [{"source_id": c["bg_id"], "source_type": "bg", "event_id": c["id"], "date": c["charge_date"], "type": c["charge_type"],
        "charge_amount": money(c.get("amount", 0)), "gst_amount": money(c.get("gst_amount", 0)), "total_amount": money(c.get("total_amount", c.get("amount", 0) + c.get("gst_amount", 0)))} for c in period_charges]
    fd_keys = ("opening_funded_principal", "funded_principal_remaining", "held_lien", "withdrawable_principal", "period_funding", "period_opening_introduced", "period_principal_released", "period_cash_received", "period_interest_received", "period_principal_loss")
    summary = {f"verified_{k}": known_sum(fd_positions, k) for k in fd_keys}
    summary.update(record_only_count=sum(f.get("funding_basis") == "record_only" for f in fd_positions), missing_history_count=len(missing))
    data = fd_positions
    if kind.startswith("bg") or kind == "links":
        summary = {"verified_active_exposure": known_sum(bg_positions, "active_exposure"),
            **charge_summary(charge_rows),
            "missing_history_count": len(missing)}
        data = bg_positions
    if kind == "links":
        unique_fds = {r["linked_fd_id"] for r in links}
        summary["verified_unique_linked_fd_principal"] = known_sum([r for r in fd_positions if r["source_id"] in unique_fds], "funded_principal_remaining")
        data = links
    if kind == "maturity":
        data = sorted([r for r in fd_positions if r["status_as_of"] != "CLOSED"], key=lambda r: r["maturity_date"] or "9999-12-31")
    eligible_ids = {r["source_id"] for r in data}
    missing = [r for r in missing if r["source_id"] in eligible_ids]
    summary["missing_history_count"] = len(missing)
    moves = [{"source_id": m["fd_id"], "source_type": "fd", "event_id": m["id"], "date": m["movement_date"],
        "principal_released": m.get("principal_returned", 0), "cash_received": m.get("amount", 0), "interest": m.get("interest_received", 0), "principal_loss": m.get("principal_loss", 0)}
        for m in movement_rows if m["fd_id"] in eligible_ids and inside(m["movement_date"], start, end)]
    from register_reports import lookup
    every = fd_positions + bg_positions + links
    sites = await lookup(user, "sites", [r.get("site_id") for r in every])
    for r in every:
        r["site"] = sites.get(r.get("site_id"), {}).get("name") or ""
    fd_no = {f["id"]: f.get("fd_number", "") for f in fds}
    for m in moves:
        m.update(fd_no=fd_no.get(m["source_id"], ""), entry="reversal" if m["principal_released"] < 0 or m["cash_received"] < 0 else "release")
    moves.sort(key=lambda m: (m["date"], m["fd_no"], m["event_id"]))
    bg_no = {b["id"]: b.get("bg_number", "") for b in bgs}
    for c in charge_rows:
        c["bg_no"] = bg_no.get(c["source_id"], "")
    names = {"fd_summary": "FD Funded Positions", "maturity": "FD Maturity as of Cutoff", "interest": "FD Ledger (Principal / Cash)",
        "bg_summary": "BG Exposure as of Cutoff", "bg_charges": "BG Dated Charges", "links": "FD–BG Collateral"}
    return report(names[kind], start, end, summary,
        basis="Funded principal minus gross principal released; cash/interest/loss separate. Record-only excluded from assets. Dated liens and unique FD collateral; restricted/unknown is not zero.",
        positions=data, period_charges=charge_rows if kind.startswith("bg") else [], period_cash_movements=moves if kind in ("fd_summary", "maturity", "interest") else [], missing_history=missing)