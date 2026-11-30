"""Read-only: Total Party Dues card + popup, Dues-by-type cards + popups, and each trade party's ledger, for every company."""
import asyncio
import json
import os
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import dues_book
import server  # noqa: F401
from control_sources import today_ist
from deps import raw_db
from routers.kpi_drilldown import kpi_drilldown
from routers.reports_simple import company_detailed_analysis, total_party_dues

TRADE = ("supplier", "subcontractor", "labour_contractor")


async def one(user):
    today = today_ist()
    card = await total_party_dues(None, None, None, None, user)
    kpis = (await company_detailed_analysis(None, None, None, None, "true", None, user))["kpis"]
    dues_cards = {k["label"]: k["value"] for k in kpis if k.get("group") == "Dues"}
    popups = {}
    for k in kpis:
        if k.get("drilldown_type") == "dues_by_type":
            d = await kpi_drilldown(user, "dues_by_type", None, None, None, k["drilldown_party_type"], None)
            popups[k["drilldown_party_type"]] = {"total": d["grand_totals"][0]["value"],
                                                 "parties": {g["key"]: g["subtotals"] for g in d["groups"]}}
    book = await dues_book.book(user)
    ledger = {p["id"]: p["balance"] for t in book["types"] for p in t["parties"] if t.get("type") in TRADE or p.get("type") in TRADE}
    party_rows = {}
    for t in card["party_types"]:
        for i in t["individuals"]:
            party_rows[i["party_id"]] = {"type": t["party_type"], "name": i["party_name"], "subtotal": i["subtotal"],
                                         "rows": {r["site_id"]: {k: v for k, v in r.items() if k != "sn"} for r in i["rows"]}}
    return {"today": today, "grand": card["grand_total"], "types": {t["party_type"]: t["subtotal"] for t in card["party_types"]},
            "parties": party_rows, "dues_cards": dues_cards, "popups": popups, "ledger": ledger}


async def main(out):
    result = {}
    async for c in raw_db.companies.find({}, {"_id": 0, "id": 1, "code": 1}):
        u = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
        if u:
            result[c["code"]] = await one(u)
    with open(out, "w") as fh:  # noqa: ASYNC230
        json.dump(result, fh, indent=1, sort_keys=True, default=str)
    print("saved", out, list(result))


asyncio.run(main(sys.argv[1]))
