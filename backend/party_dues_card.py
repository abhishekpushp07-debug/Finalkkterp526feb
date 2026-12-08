"""Total Party Dues card and its popups: every individual's own ledger (the Dues & Advance Book's engine), from the beginning
to today. Dues and advance are two figures, never netted. A lender's baaki is split into loan principal, interest and other.
TDS (to Govt) = the ledger's "Individual TDS" entries, shown apart from the money paid; it is not owed to the party."""
import asyncio
from collections import defaultdict

from fastapi import HTTPException

import dues_book
from control_sources import today_ist
from supplier_settlement import money
from transaction_queries import site_scope
from universal_book import positions

REMARK = {"DUES": "DUE", "ADVANCE": "ADVANCE", "SETTLED": "SETTLED"}
BILL_LABELS = {"bills": "Bills", "challans": "Bina-bill challan", "opening": "Opening due", "salary": "Salary earned", "loan": "Loan principal received",
               "interest": "Loan interest", "other": "Other"}
PAID_LABELS = {"cash": "Paid (bank / cash / wallet)", "tds": "TDS (to Govt)", "advance": "Advance",
               "recovery": "Recovered from salary", "opening_advance": "Opening advance", "other": "Other"}


def parts(pos):
    """The ledger's split of one position; from the beginning an undated opening sits with the bills (due) or the payments (advance)."""
    bill, paid, before = dict(pos["bill_parts"]), dict(pos["pay_parts"]), pos["before_balance"]
    if before < 0:
        bill["opening"] = money(bill.get("opening", 0) - before)
    if before > 0:
        paid["opening_advance"] = money(paid.get("opening_advance", 0) + before)
    return bill, paid


def line(pos):
    """One ledger position: Bill (all the ledger's bill side), TDS (to Govt), Paid (rest of the paid side), Status = his balance."""
    f = dues_book.figures(pos, True)
    bill, paid = parts(pos)
    tds = money(paid.get("tds", 0))
    return {"bill_total": f["billed"], "tds_total": tds, "pay_total": money(f["paid"] - tds), "status": f["balance"],
            "remarks": REMARK[f["status"]], "bill_parts": bill, "pay_parts": paid}


def loan_split(row, principal, interest):
    """What we still owe a lender, split: loan principal, interest, other (opening / other payments). Plus = we owe."""
    owed = money(-row["status"])
    return {"principal_due": money(principal), "interest_due": money(interest), "other_due": money(owed - principal - interest)}


async def lender_effects(user, lender_ids, end, requested):
    """Per lender and site: sum of the ledger's principal and interest effects, from the lender's own statement."""
    from routers.transactions import get_party_ledger
    gate = asyncio.Semaphore(8)

    async def one(pid):
        async with gate:
            try:
                ledger = await get_party_ledger(pid, None, end, requested, False, user, 1, 10000)
            except HTTPException as error:
                if error.status_code == 403:
                    raise
                return pid, None
        sums = defaultdict(lambda: [0.0, 0.0])
        for r in ledger["entries"]:
            sums[r.get("site_id")][0] += r.get("principal_effect") or 0
            sums[r.get("site_id")][1] += r.get("interest_effect") or 0
        return pid, sums

    return dict(await asyncio.gather(*(one(pid) for pid in lender_ids)))


def jod(lines):
    """Sum of individuals, the Dues & Advance Book way: dues and advance stay apart."""
    add = lambda key, rows=lines: money(sum(r[key] for r in rows))
    dues = [r for r in lines if r["remarks"] == "DUE"]
    advance = [r for r in lines if r["remarks"] == "ADVANCE"]
    out = {"count": len(lines), "bill_total": add("bill_total"), "tds_total": add("tds_total"), "pay_total": add("pay_total"),
           "dues": money(sum(-r["status"] for r in dues)), "advance": money(sum(r["status"] for r in advance)),
           "dues_count": len(dues), "advance_count": len(advance), "settled_count": len(lines) - len(dues) - len(advance)}
    owed = [r for r in dues if "principal_due" in r]   # the lenders we owe: their split adds up to their dues
    if any("principal_due" in r for r in lines):
        out.update({key: add(key, owed) for key in ("principal_due", "interest_due", "other_due")})
    return out


async def view(user, sites=None, party_types=None, end=None):
    end = min(end or today_ist(), today_ist())   # Phase 3: a card's own last day (never past today)
    allowed = site_scope(user, sites).get("site_id", {}).get("$in")   # a site-limited person: only his sites, always
    requested = ",".join(allowed) if allowed else None
    data = await positions.collect(user, dues_book.BEGINNING, end, requested, party_types or None, None, False)
    entries = [e for e in data["parties"] if not e.get("ledger_error")]
    effects = await lender_effects(user, [e["party"]["id"] for e in entries if e["party"].get("party_type") == "lender"], end, requested)
    labels = await dues_book.type_labels(user["company_id"])
    by_type = defaultdict(list)
    for e in entries:
        party = e["party"]
        rows = [{"site_id": r["site_id"], "site_name": r["site_name"] if r["site_id"] else "Site not set", **line(r)} for r in e["rows"]]
        subtotal = line(e["subtotal"])
        sums = effects.get(party["id"])
        if sums is not None:
            for r in rows:
                r.update(loan_split(r, *sums.get(r["site_id"], (0.0, 0.0))))
            subtotal.update(loan_split(subtotal, sum(v[0] for v in sums.values()), sum(v[1] for v in sums.values())))
        by_type[party.get("party_type") or "other"].append(
            {"party_id": party["id"], "party_name": party["name"], "rows": rows, "subtotal": subtotal})
    types = [{"party_type": code, "label": dues_book.label_of(labels, code), "individuals": sorted(mine, key=lambda i: i["party_name"].lower()),
              "subtotal": jod([i["subtotal"] for i in mine])} for code, mine in by_type.items()]
    return {"as_of": end, "types": types, "grand_total": jod([i["subtotal"] for t in types for i in t["individuals"]]),
            "labels": labels, "bill_labels": BILL_LABELS, "paid_labels": PAID_LABELS,
            "unread": data["incomplete"], "notes": [w["reason"] for w in data["warnings"]][:20], "allowed_site_ids": allowed}
