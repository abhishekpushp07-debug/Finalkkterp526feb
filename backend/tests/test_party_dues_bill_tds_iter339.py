"""Total Party Dues: TDS is not owed to the party, so card, popup and ledger agree. Read only.
2026-11-30 (a): bill TDS taken off. 2026-11-30 (b): the card follows every ledger; the column is "TDS (to Govt)" = the ledger's
Individual TDS entries (bill, payment or salary), so it is at least the bill TDS of that party and site."""
from deps import raw_db
from supplier_settlement import money
from tests import test_cash_rules_lender_iter281 as plain
from tests import test_fd_bg_card_blocks_iter291 as base

st = base.st   # ST7301 owner (has bills with Individual TDS)
w = plain.w    # WA2606 owner (no TDS)
TRADE = ("supplier", "subcontractor", "labour_contractor")


def get(fx, path, **params):
    r = fx["call"]("GET", path, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def withheld(fx):
    rows = fx["run"](raw_db.bills.aggregate([{"$match": {"company_id": fx["cid"], "bill_type": {"$ne": "site_transfer_bill"}, "withholding_amount": {"$gt": 0}}},
                                             {"$group": {"_id": {"p": "$party_id", "s": "$site_id"}, "t": {"$sum": "$withholding_amount"}}}]).to_list(None))
    return {(r["_id"]["p"], r["_id"]["s"]): money(r["t"]) for r in rows}


def test_every_row_takes_the_tds_off(st):
    data, cut = get(st, "/simple-reports/company/total-party-dues"), withheld(st)
    assert cut, "ST7301 keeps bills with Individual TDS"
    seen = 0
    for t in data["party_types"]:
        for ind in t["individuals"]:
            for r in ind["rows"]:
                bill_tds = cut.get((ind["party_id"], r["site_id"]), 0)
                assert r["tds_total"] >= bill_tds
                assert r["status"] == money(r["pay_total"] - (r["bill_total"] - r["tds_total"]))
                seen += bool(bill_tds)
            sub = ind["subtotal"]
            assert sub["status"] == money(sub["pay_total"] - (sub["bill_total"] - sub["tds_total"]))
    assert seen > 0
    g = data["grand_total"]
    assert g["tds_total"] == money(sum(t["subtotal"]["tds_total"] for t in data["party_types"]))


def test_trade_party_on_the_card_equals_his_ledger(st):
    data = get(st, "/simple-reports/company/total-party-dues")
    card = {ind["party_id"]: ind["subtotal"] for t in data["party_types"] if t["party_type"] in TRADE for ind in t["individuals"]}
    book = get(st, "/dues-advance-book")
    ledger = {p["id"]: p["balance"] for t in book["types"] for p in t["parties"] if p.get("type") in TRADE}
    cut_parties = {p for p, _ in withheld(st)}
    assert cut_parties & set(ledger), "a TDS party is in the book"
    for pid, bal in ledger.items():
        assert money(card[pid]["status"]) == bal, pid
    p10 = next(i for t in data["party_types"] for i in t["individuals"] if i["party_name"] == "TEST P10 TDS Supplier")
    assert p10["subtotal"]["status"] == -169457.47   # re-based 2026-12-07: + Rs 5,800 of his un-billed challans (Kharcha Pocket 2)


def test_insights_cards_are_the_book(st):
    kpis = {k["label"]: k for k in get(st, "/simple-reports/company/detailed-analysis")["kpis"] if k.get("group") == "Dues"}
    book = get(st, "/dues-advance-book")
    for t in book["types"]:
        assert kpis[f"Dues — {t['type'].title()}"]["value"] == t["total"]["dues"]
    assert kpis["Total Dues (All Party Types)"]["value"] == book["summary"]["dues"]
    assert "TDS (to Govt)" in kpis["Dues — Supplier"]["details"]["note"]


def test_dues_by_type_popup_shows_tds_and_matches_the_card(st):
    d = get(st, "/simple-reports/kpi-drilldown", type="dues_by_type", party_type="supplier")
    assert any(c["key"] == "tds" for c in d["columns"])
    tds_card = next(t for t in d["grand_totals"] if t["label"] == "TDS (to Govt)")
    assert tds_card["value"] == money(sum(r["tds"] for g in d["groups"] for r in g["rows"]))
    for g in d["groups"]:
        for r in g["rows"]:
            assert r["outstanding"] == money(r["billed"] - r["tds"] - r["paid"])


def test_company_without_tds(w):
    assert not withheld(w)
    data = get(w, "/simple-reports/company/total-party-dues")
    for t in data["party_types"]:
        for ind in t["individuals"]:
            for r in ind["rows"]:
                assert r["tds_total"] == 0 and r["status"] == money(r["pay_total"] - r["bill_total"])
    d = get(w, "/simple-reports/kpi-drilldown", type="dues_by_type", party_type="supplier")
    assert [c["key"] for c in d["columns"]] == ["site", "billed", "paid", "outstanding"]
    assert [t["label"] for t in d["grand_totals"]] == ["Total Dues", "Advance with them (not netted)", "Parties"]
