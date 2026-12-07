"""Contractor deals C5 (owner 2026-12-07): a ledger system, never bill settlement. A payment (bank Payment or wallet spend) may
name one deal of the contractor at that site; it then counts in that deal's ledger, even above the bills (advance) or for old
dues. Bills carry their deal (sc_deal_id). Rows without a deal (opening, older bills / payments) are "Common". The combined
contractor ledger is the existing party ledger, unchanged: every deal ledger + Common add up to it."""
from fastapi import HTTPException

from deps import db
from master_changes import GONE
from supplier_settlement import money

COMMON = "Common (bina deal)"


async def pay_fields(user, site_id, party_id, deal_id):
    """{sc_deal_id, sc_deal_name} for a payment of this contractor at this site; no deal = Common. A Band deal still takes old dues."""
    if not deal_id:
        return {"sc_deal_id": None, "sc_deal_name": None}
    deal = await db.sc_deals.find_one({"company_id": user["company_id"], "id": deal_id, "status": GONE}, {"_id": 0, "id": 1, "name": 1, "site_id": 1, "party_id": 1})
    if not deal:
        raise HTTPException(404, "Deal nahi mila")
    if (deal["site_id"], deal["party_id"]) != (site_id, party_id):
        raise HTTPException(409, "Yeh deal is site / contractor ka nahi hai; site aur party ke hisaab se deal chuniye")
    return {"sc_deal_id": deal["id"], "sc_deal_name": deal["name"]}


def book(head, rows):
    running, out = 0.0, []
    for row in rows:
        running = money(running + row["debit"] - row["credit"])
        out.append({**row, "balance": running})
    return {**head, "billed": money(sum(r["debit"] for r in rows)), "paid": money(sum(r["credit"] for r in rows)), "balance": running, "rows": out}


async def deal_ledgers(user, party_id, site_id=None):
    """Per deal: the party-ledger rows of its bills and payments (dated, running balance), + Common, + the combined summary."""
    from routers.transactions import get_party_ledger
    from sc_deals import of_sites
    from labour_register import site_ids_of
    from transaction_queries import assert_site_access
    if site_id:
        assert_site_access(user, site_id)
    cid = user["company_id"]
    data = await get_party_ledger(party_id, None, None, site_id, include_links=False, user=user, page_size=10000)
    if data.get("entries_complete") is False:
        raise HTTPException(409, "Ledger bahut lamba hai; site chun kar dekhiye")
    rows = data.get("entries") or []
    bill_ids = list({r["entity_id"] for r in rows if r.get("entity_type") == "bill"})
    pay_ids = list({r["entity_id"] for r in rows if r.get("entity_type") == "payment"})
    deal_of = {b["id"]: b.get("sc_deal_id") for b in await db.bills.find({"company_id": cid, "id": {"$in": bill_ids}}, {"_id": 0, "id": 1, "sc_deal_id": 1}).to_list(None)}
    deal_of.update({p["id"]: p.get("sc_deal_id") for p in await db.payments.find({"company_id": cid, "id": {"$in": pay_ids}}, {"_id": 0, "id": 1, "sc_deal_id": 1}).to_list(None)})
    allowed = site_ids_of(user)
    deals = [d for d in await of_sites(cid, [site_id] if site_id else None, party_id) if d["status"] != "deleted" and (allowed is None or d["site_id"] in allowed)]
    parts = {d["id"]: [] for d in deals}
    common = []
    for row in rows:
        parts.get(deal_of.get(row.get("entity_id")), common).append(row)
    heads = [{"id": d["id"], "name": d["name"], "kind": d.get("kind"), "status": d["status"], "site_id": d["site_id"], "site_name": d.get("site_name")} for d in deals]
    return {"party": data["party"], "site_id": site_id, "combined": data["summary"],
            "deals": [book(h, parts[h["id"]]) for h in heads], "common": book({"id": None, "name": COMMON}, common),
            "basis": "Har deal ka apna ledger: uske bill (+) aur us deal par diye payment (−). Payment kisi bill se nahi judta; zyada diya to advance. "
                     "Bina deal ke purane bill / payment / opening Common me. Sab deal + Common = poora contractor ledger."}
