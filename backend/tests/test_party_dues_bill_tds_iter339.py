"""Total Party Dues (2026-11-30): bill TDS is not owed to the party, so card, popup and ledger agree. Read only."""
from deps import raw_db
from supplier_settlement import money
from tests import test_cash_rules_lender_iter281 as plain
from tests import test_fd_bg_card_blocks_iter291 as base

st = base.st   # ST7301 owner (has bills with Individual TDS)
w = plain.w    # WA2606 owner (no bill TDS)
TRADE = ("supplier", "subcontractor", "labour_contractor")


def get(fx, path, **params):
    r = fx["call"]("GET", path, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def withheld(fx):
    rows = fx["run"](raw_db.bills.aggregate([{"$match": {"company_id": fx["cid"], "bill_type": {"$ne": "site_transfer_bill"}, "withholding_amount": {"$gt": 0}}},
                                             {"$group": {"_id": {"p": "$party_id", "s": "$site_id"}, "t": {"$sum": "$withholding_amount"}}}]).to_list(None))
    return {(r["_id"]["p"], r["_id"]["s"]): money(r["t"]) for r in rows}


def test_every_row_takes_the_bill_tds_off(st):
    data, cut = get(st, "/simple-reports/company/total-party-dues"), withheld(st)
    assert cut, "ST7301 keeps bills with Individual TDS"
    seen = 0
    for t in data["party_types"]:
        for ind in t["individuals"]:
            for r in ind["rows"]:
                tds = cut.get((ind["party_id"], r["site_id"]), 0) if t["party_type"] != "staff (salary)" else 0
                assert r["tds_total"] == tds
                assert r["status"] == money(r["pay_total"] - (r["bill_total"] - tds))
                seen += bool(tds)
            sub = ind["subtotal"]
            assert sub["status"] == money(sub["pay_total"] - (sub["bill_total"] - sub["tds_total"]))
    assert seen > 0
    g = data["grand_total"]
    assert g["tds_total"] == money(sum(t["subtotal"]["tds_total"] for t in data["party_types"]))
    assert g["status"] == money(g["pay_total"] - (g["bill_total"] - g["tds_total"]))


def test_trade_party_on_the_card_equals_his_ledger(st):
    data = get(st, "/simple-reports/company/total-party-dues")
    card = {ind["party_id"]: ind["subtotal"] for t in data["party_types"] if t["party_type"] in TRADE for ind in t["individuals"]}
    book = get(st, "/dues-advance-book")
    ledger = {p["id"]: p["balance"] for t in book["types"] for p in t["parties"] if p.get("type") in TRADE}
    cut_parties = {p for p, _ in withheld(st)}
    assert cut_parties & set(ledger), "a TDS party is in the book"
    for pid, bal in ledger.items():
        assert money(card[pid]["status"]) == bal, pid


def test_insights_cards_take_the_bill_tds_off(st):
    kpis = {k["label"]: k for k in get(st, "/simple-reports/company/detailed-analysis")["kpis"] if k.get("group") == "Dues"}
    for pt in ("supplier", "subcontractor"):
        ids = [p["id"] for p in st["run"](raw_db.parties.find({"company_id": st["cid"], "party_type": pt, "status": "active"}, {"_id": 0, "id": 1}).to_list(None))]
        bills = st["run"](raw_db.bills.find({"company_id": st["cid"], "party_id": {"$in": ids}, "bill_type": {"$ne": "site_transfer_bill"}},
                                            {"_id": 0, "grand_total": 1, "total_amount": 1, "withholding_amount": 1}).to_list(None))
        paid = st["run"](raw_db.payments.find({"company_id": st["cid"], "party_id": {"$in": ids}}, {"_id": 0, "amount": 1}).to_list(None))
        due = sum((b["grand_total"] if b.get("grand_total") is not None else b.get("total_amount", 0)) - (b.get("withholding_amount") or 0) for b in bills) - sum(p["amount"] for p in paid)
        assert kpis[f"Dues — {pt.title()}"]["value"] == money(max(0, due))
        assert "bill TDS" in kpis[f"Dues — {pt.title()}"]["details"]["formula"]
    total = kpis["Total Dues (All Party Types)"]
    assert total["value"] == money(sum(k["value"] for label, k in kpis.items() if label.startswith("Dues — ")))


def test_dues_by_type_popup_shows_bill_tds_and_matches_the_card(st):
    d = get(st, "/simple-reports/kpi-drilldown", type="dues_by_type", party_type="supplier")
    assert any(c["key"] == "bill_tds" for c in d["columns"])
    cut = withheld(st)
    tds_card = next(t for t in d["grand_totals"] if t["label"] == "Bill TDS (to Govt)")
    ids = {g["key"] for g in d["groups"]}
    assert tds_card["value"] == money(sum(v for (p, _), v in cut.items() if p in ids))
    for g in d["groups"]:
        r = g["rows"][0]
        assert r["outstanding"] == money(r["total_billed"] - r["bill_tds"] - r["paid"])


def test_company_without_bill_tds_is_unchanged(w):
    assert not withheld(w)
    data = get(w, "/simple-reports/company/total-party-dues")
    for t in data["party_types"]:
        for ind in t["individuals"]:
            for r in ind["rows"]:
                assert r["tds_total"] == 0 and r["status"] == money(r["pay_total"] - r["bill_total"])
    d = get(w, "/simple-reports/kpi-drilldown", type="dues_by_type", party_type="supplier")
    assert [c["key"] for c in d["columns"]] == ["opening", "bills", "total_billed", "paid", "outstanding"]
    assert [t["label"] for t in d["grand_totals"]] == ["Total Outstanding", "Parties"]
