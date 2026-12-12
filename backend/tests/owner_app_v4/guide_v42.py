"""Guide 4.2 samples (ST7301 / WA2606, Jaanch only — nothing is saved): refreshes the v4 and 4.1 samples (Create menu = 13, every form's shape,
Checking cards with can_decide, photos with pdfs), then writes the 4.2 ones: /version with drafts, a Jaanch answer for each of the 6 new forms,
Trip's double-fare warning, a checks-only Jaanch (the Owner's switch on for one call, then off again) and two create-only lists (names only)."""
import json
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tools")

import guide_v4_proof as v4  # noqa: E402
import guide_v41 as v41  # noqa: E402
import probe  # noqa: E402

DOOR = "/api/owner-app/v1"
SIX = "2ea338ed-6ee7-4632-9119-507b97486aa9"   # TEST v42 Create Only Six (ST7301)
SITE, OTHER = "19d839b6-160b-4059-a39b-fbf5d0488528", "4784f552-7518-428b-9b16-f7ef423f3cf7"   # S1 Site (stock), S1 Site 230741
DAY = "2026-12-12"
db = probe.db
cid = db.companies.find_one({"code": "ST7301"})["id"]
write = v41.write


def whole(name: str, body: dict) -> None:   # R-BUG-366: a Jaanch answer is short; its preview list is kept whole (no "... N more")
    (v41.OUT / "samples" / f"{name}.json").write_text(v41.guide.clean(json.dumps(body, indent=1, ensure_ascii=False)) + "\n")
    print(name, sorted(body))


def opts(key, name, query="", who=None):
    return probe.get("ST7301", f"{DOOR}/create/{key}/options/{name}{query}", who).json().get("options") or []


def jaanch(key, values):
    body = probe.post("ST7301", f"{DOOR}/create/{key}/jaanch", {"values": values}).json()
    assert body.get("ok") or body.get("warning"), (key, body)
    return body


def with_services(key, list_name, list_key="parties"):
    return next((p, rows) for p in opts(key, list_key) if p["name"].startswith("TEST") for rows in [opts(key, "services", f"?party_id={p['id']}")] if rows)


def new_forms() -> dict:
    stock = db.inventory_stock.find_one({"company_id": cid, "site_id": SITE, "quantity": {"$gte": 1}}, {"_id": 0, "id": 1, "item_id": 1, "wp_stage_id": 1})
    sid = stock.get("id") or f"{stock['item_id']}:{stock.get('wp_stage_id') or ''}"
    rated = set(db.service_rates.distinct("party_id", {"company_id": cid}))
    man = next(c for c in opts("labour", "contractors") if c["id"] in rated and c["name"].startswith("TEST") and opts("labour", "services", f"?party_id={c['id']}"))
    work = opts("labour", "services", f"?party_id={man['id']}")
    stages = opts("labour", "stages", f"?site_id={OTHER}&party_id={man['id']}")
    parts = opts("labour", "parts", f"?site_id={OTHER}&party_id={man['id']}")
    trip_party, trip_rows = with_services("trip", "services")
    kiraya_party, kiraya_rows = with_services("kiraya", "services")
    usage = lambda p, rows, extra: {"entry_date": DAY, "site_id": OTHER, "party_id": p["id"], "lines": [{"item_id": rows[0]["id"], "quantity": 1}],  # noqa: E731
                                    "cuts": [{"label": "Sample diesel diya", "amount": 0.5}], "remarks": "Sample Jaanch", **extra}
    return {
        "site-transfer": {"transfer_date": DAY, "source_site_id": SITE, "destination_site_id": OTHER, "remarks": "Sample Jaanch",
                          "line_items": [{"stock_id": sid, "quantity": 1, "rate": 10}]},
        "labour": {"entry_date": DAY, "site_id": OTHER, "party_id": man["id"], "attendance": [{"item_id": work[0]["id"], "day_type": "full", "count": 2}],
                   "remarks": "Sample Jaanch", **({"stage": "outside"} if stages else {}), **({"deal_part_id": "none"} if parts and not stages else {})},
        "trip": usage(trip_party, trip_rows, {"vehicle_no": "SAMPLE 01", "from_place": "Yard", "to_place": "Site", "material": "Gitti"}),
        "kiraya": usage(kiraya_party, kiraya_rows, {"thing_no": "SAMPLE JCB", "meter_start": 10, "meter_end": 13.5, "meter_in_line": True}),
        "fee": {"entry_date": DAY, "site_id": OTHER, "party_id": opts("fee", "consultants")[0]["id"], "work": "Sample site visit", "amount": 1000,
                "gst_percent": 18, "tds_percent": 10, "remarks": "Sample Jaanch"},
        "other-income": {"site_id": OTHER, "income_source": "Scrap Sale", "received_from": "Sample kabadi", "income_date": DAY, "payment_mode": "both",
                         "cash_amount": 100, "bank_amount": 50.5, "bank_account_id": opts("other-income", "banks")[0]["id"], "remarks": "Sample Jaanch"},
    }


def samples() -> None:
    write("version", probe.get("ST7301", f"{DOOR}/version").json())
    values = new_forms()
    for key, v in values.items():
        whole(f"create.{key}.jaanch", {"values": v, "answer": jaanch(key, v)})
    challan = db.challans.find_one({"company_id": cid, "party_type": "supplier", "transport_charge": {"$gt": 0}, "checked_status": {"$ne": "rejected"}},
                                   {"_id": 0, "challan_no": 1})["challan_no"]
    trip = {**values["trip"], "supplier_challan_no": challan}
    whole("create.trip.jaanch-warning", {"values": trip, "answer": jaanch("trip", trip)})
    switch = "/api/owner-app-links/jaanch"
    assert probe.post("ST7301", switch, {"checks_only": True}).status_code == 200
    try:
        whole("create.other-income.jaanch-checks-only", {"values": values["other-income"], "answer": jaanch("other-income", values["other-income"])})
    finally:
        assert probe.post("ST7301", switch, {"checks_only": False}).status_code == 200
    assert jaanch("other-income", values["other-income"]).get("mode") == "trial"
    write("create-only.labour.contractors", probe.get("ST7301", f"{DOOR}/create/labour/options/contractors", SIX).json())
    write("create-only.trip.services", probe.get("ST7301", f"{DOOR}/create/trip/options/services?party_id={values['trip']['party_id']}", SIX).json())


if __name__ == "__main__":
    v4.samples()
    v41.samples()
    samples()
