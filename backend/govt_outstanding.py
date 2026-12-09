"""Owner 8 Dec 2026: Govt pending = gross not yet certified + retention not yet back. TDS / GST / Other cuts are kharcha, never pending.
Owner 9 Dec: a Time Extension held back by the department (not a penalty) waits like retention: its own box, inside pending."""
from receipt_reports import receipt_report
from supplier_settlement import money

BOXES = ("tax_credit", "refundable", "non_refundable", "retention_due", "retention_deferred", "te_held", "pending")


def bill(r: dict) -> dict:
    known = r.get("earned_retention") is not None  # an older receipt without classification: its retention stays Deferred
    left = money((r["earned_retention"] or 0) + (r["deferred_retention"] or 0)) if known else r["recorded_retention"]
    due = r["earned_retention"] if known else 0.0
    unbilled = max(money(r["expected"] - r["recorded_gross"]), 0.0) if r["source_type"] == "receipt" else 0.0
    te = r["te_held_left"] if r.get("te_held_left") is not None else r.get("recorded_te_held", 0.0)
    return {"id": r["source_id"], "source_type": r["source_type"], "receipt_no": r["receipt_no"], "ra_bill_no": r["ra_bill_no"],
            "date": r["date"], "site_id": r["site_id"], "site": r["site"], "expected": r["expected"], "received": r["cash_received_to_date"],
            "tax_credit": money(r["recorded_tds"] + r["recorded_gst"]), "non_refundable": money(r["recorded_other"] - r.get("recorded_te_held", 0.0)), "refundable": left,
            "retention_due": due, "retention_deferred": money(left - due), "retention_due_on": r["retention_due_on"], "pending": money(unbilled + left + te),
            "retention_basis": r.get("retention_basis") or "", "te_held": te, "te_due_on": r.get("te_due_on") or ""}


async def govt_bills(user: dict, site_ids: str | None, date_from: str | None, date_to: str | None) -> tuple[list, dict]:
    """Every live RA bill (receipt or opening) as of date_to, one row each; the boxes add up the same rows."""
    report = await receipt_report(user, None, date_to, site_ids)
    rows = [r for r in report["sections"]["positions"]
            if r.get("status") not in ("reversed", "not_yet_effective") and (not date_from or r["date"] >= date_from)]
    bills = [bill(r) for r in rows]
    boxes = {k: money(sum(b[k] for b in bills)) for k in BOXES}
    return bills, {**boxes, "recoverable_now": boxes["retention_due"]}


async def retention_due(user: dict, site_ids: str | None) -> dict:
    """Dashboard reminder: retention whose return date has passed (as of today) and is still not back, per site."""
    bills, _ = await govt_bills(user, site_ids, None, None)
    sites = {}
    for b in (b for b in bills if b["retention_due"] > 0.004):
        row = sites.setdefault(b["site_id"], {"site_id": b["site_id"], "site": b["site"], "amount": 0.0, "bills": 0})
        row["amount"], row["bills"] = money(row["amount"] + b["retention_due"]), row["bills"] + 1
    rows = sorted(sites.values(), key=lambda s: -s["amount"])
    held = [{"site_id": b["site_id"], "site": b["site"], "receipt_no": b["receipt_no"], "amount": b["te_held"], "due_on": b["te_due_on"]}
            for b in bills if b["te_held"] > 0.004]   # owner 9 Dec: its own line; the return date may not be known
    return {"total": money(sum(s["amount"] for s in rows)), "bills": sum(s["bills"] for s in rows), "sites": rows,
            "te_held": {"total": money(sum(h["amount"] for h in held)), "bills": len(held), "rows": sorted(held, key=lambda h: (h["due_on"] or "9999", -h["amount"]))}}
