"""Phase 2.5a Fees (owner 2026-12-07, Kharcha ka Ek Niyam M5a): a fee entry is itself the consultant's bill — tareekh, site,
kaam / stage / visit, rakam, GST, TDS. It goes to Checking like every bill; it changes only here, with a reason (back to Checking).
TDS is noted on the entry and cut at payment ('Payment + TDS'), so the dues stay the full bill and kharcha stays the payment."""
from fastapi import HTTPException

import direct_bills as dbl
import usage_register as ur
from agreements import amounts, gst_in, money_in
from labour_register import clean, valid_date
from supplier_settlement import money

SOURCE = "fee_entry"
UNIT = "fees"
FEES = ur.Book(key="fee_register", model="fees", prefix="FE", name="Fee Register", who="Consultant", one="fee entry",
               lines_hint="", ref="fee", extra=dbl.no_extra)
AGREEMENT = {"prefix": "FA", "name": "Fee agreement", "item": "Kis kaam ki fees"}


async def fields(user, body):
    """Checked fields of a fee entry: the bill's head and money part."""
    day = valid_date(body.entry_date)
    party, site = await dbl.party_and_site(FEES, user, body)
    work = clean(body.work, 120, "Kaam")
    if not work:
        raise HTTPException(400, "Kaam / stage / visit likhiye")
    amount, gst, tds = money_in(body.amount, "Fees ki rakam"), gst_in(body.gst_percent), float(body.tds_percent or 0)     # 0-30% by FeeBody
    head = {"bill_date": day, "due_date": day, "physical_receipt_date": day, "site_id": site["id"], "project_id": site.get("project_id"),
            "party_id": party["id"], "party_type": party["party_type"], "fee_work": work, "fee_tds_percent": tds,
            "fee_tds_expected": money(amount * tds / 100), "supplier_invoice_no": clean(body.party_bill_no, 40, "Consultant ka bill no") or None,
            "remarks": clean(body.remarks, 500, "Remarks")}
    return head, amounts(amount, gst, work, UNIT, "Fee entry")


async def create(user, body):
    dbl.can_write(FEES, user, "create")
    return await dbl.create(FEES, SOURCE, user, *await fields(user, body))


async def load(user, bill_id):
    return await dbl.load(user, SOURCE, bill_id)


async def edit(user, bill_id, body):
    dbl.can_write(FEES, user, "edit")
    before = await dbl.own(user, SOURCE, bill_id)
    reason = ur.reason_of(body.reason)
    return await dbl.edit(FEES, SOURCE, user, before, *await fields(user, body), reason)


async def listing(user, date_from=None, date_to=None, site_ids=None, party_id=None):
    rows = await dbl.find(user, SOURCE, date_from, date_to, site_ids, party_id)
    live = [r for r in rows if r.get("checked_status") != "rejected"]
    total = {"entries": len(rows), "amount": money(sum(r["subtotal"] for r in live)), "gst": money(sum(r.get("gst_amount") or 0 for r in live)),
             "grand_total": money(sum(r["grand_total"] for r in live)), "tds": money(sum(r.get("fee_tds_expected") or 0 for r in live))}
    return {"entries": rows, "totals": total}


ensure_indexes = dbl.ensure_indexes
