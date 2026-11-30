"""Total Party Dues follows every party's own ledger (2026-11-30): lender (principal + interest), staff (one line), opening baaki.
Card, popup, "Dues — type" popups and the Dues & Advance Book agree. Read only."""
import copy

import dues_book
import party_dues_card
from deps import raw_db
from routers.kpi_drilldown import kpi_drilldown
from routers.reports_simple import company_detailed_analysis, total_party_dues
from supplier_settlement import money
from tests import test_cash_rules_lender_iter281 as plain
from tests import test_fd_bg_card_blocks_iter291 as base

st = base.st   # ST7301 (trade, staff, bill + payment TDS)
w = plain.w    # WA2606 (many lenders)


def owner(fx, code):
    c = fx["run"](raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))
    return fx["run"](raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0}))


def everything(fx, user):
    kpis = fx["run"](company_detailed_analysis(None, None, None, None, "true", None, user))["kpis"]
    return ({k["label"]: k for k in kpis if k.get("group") == "Dues"}, fx["run"](total_party_dues(None, None, None, None, user)),
            fx["run"](dues_book.book(user)))


def parties_of(popup):
    return {i["party_id"]: (t["party_type"], i) for t in popup["party_types"] for i in t["individuals"]}


def test_card_equals_the_dues_and_advance_book_in_every_company(w):
    for code in ("ST7301", "WA2606", "JO2026", "FU1750", "NI0901"):
        user = owner(w, code)
        cards, popup, book = everything(w, user)
        assert cards["Total Dues (All Party Types)"]["value"] == book["summary"]["dues"] == popup["grand_total"]["dues"], code
        assert popup["grand_total"]["advance"] == book["summary"]["advance"], code
        for t in book["types"]:
            assert cards[f"Dues — {t['type'].title()}"]["value"] == t["total"]["dues"], (code, t["type"])


def test_every_party_on_the_popup_is_his_ledger_balance(w):
    for code in ("ST7301", "WA2606", "JO2026", "FU1750"):
        _, popup, book = everything(w, owner(w, code))
        mine = parties_of(popup)
        ledger = {p["id"]: p for t in book["types"] for p in t["parties"]}
        assert set(mine) == set(ledger), code
        for pid, p in ledger.items():
            sub = mine[pid][1]["subtotal"]
            assert sub["status"] == p["balance"] and sub["remarks"] == {"DUES": "DUE"}.get(p["status"], p["status"]), (code, p["name"])
            assert money(sub["pay_total"] + sub["tds_total"] - sub["bill_total"]) == sub["status"]
            assert sub["bill_total"] == p["billed"] and money(sub["pay_total"] + sub["tds_total"]) == p["paid"]


def test_no_staff_salary_twice_and_opening_counted(w):
    _, popup, _ = everything(w, owner(w, "FU1750"))
    assert "staff (salary)" not in [t["party_type"] for t in popup["party_types"]]
    hhhh = next(i for t in popup["party_types"] for i in t["individuals"] if i["party_name"] == "Hhhh")
    assert hhhh["subtotal"]["status"] == -555.0 and hhhh["subtotal"]["bill_parts"].get("opening") == 555.0
    staff = next(t for t in popup["party_types"] if t["party_type"] == "staff")
    ids = [i["party_id"] for i in staff["individuals"]]
    assert len(ids) == len(set(ids))


def test_lender_due_is_principal_plus_interest_as_his_ledger(w):
    user = owner(w, "WA2606")
    _, popup, _ = everything(w, user)
    lenders = next(t for t in popup["party_types"] if t["party_type"] == "lender")
    assert lenders["individuals"]
    from routers.transactions import get_party_ledger
    for ind in lenders["individuals"]:
        sub = ind["subtotal"]
        assert money(sub["principal_due"] + sub["interest_due"] + sub["other_due"]) == money(-sub["status"])
        for r in ind["rows"]:
            assert money(r["principal_due"] + r["interest_due"] + r["other_due"]) == money(-r["status"])
        led = w["run"](get_party_ledger(ind["party_id"], None, popup["as_of"], None, False, user, 1, 10000))["summary"]
        assert sub["principal_due"] == led["principal_outstanding"] and sub["interest_due"] == led["interest_payable_net"], ind["party_name"]
        assert money(-sub["status"]) == led["closing_balance"]
    t = lenders["subtotal"]
    assert money(t["principal_due"] + t["interest_due"] + t["other_due"]) == t["dues"]   # split of the lenders we owe


def test_lender_popup_shows_principal_and_interest_apart(w):
    user = owner(w, "WA2606")
    cards, _, _ = everything(w, user)
    d = w["run"](kpi_drilldown(user, "dues_by_type", None, None, None, "lender", None))
    grand = {g["label"]: g["value"] for g in d["grand_totals"]}
    assert grand["Total Dues"] == cards["Dues — Lender"]["value"] > 0
    assert {"principal_due", "interest_due"} <= {c["key"] for c in d["columns"]}
    assert money(grand["Loan principal due"] + grand["Loan interest due"]) == money(sum(g["outstanding"] for g in d["groups"]))
    for g in d["groups"]:
        assert g["outstanding"] == money(sum(r["outstanding"] for r in g["rows"]))


def test_type_popup_total_is_the_card_for_every_type(st):
    user = owner(st, "ST7301")
    cards, _popup, _ = everything(st, user)
    for label, k in cards.items():
        if k.get("drilldown_type") != "dues_by_type":
            continue
        d = st["run"](kpi_drilldown(user, "dues_by_type", None, None, None, k["drilldown_party_type"], None))
        assert d["grand_totals"][0] == {"label": "Total Dues", "value": k["value"], "type": "currency"}, label
        due = money(sum(g["outstanding"] for g in d["groups"] if g["status_label"] == "DUE"))
        assert due == k["value"], label


def test_site_limited_person_sees_only_his_sites(st):
    user = copy.deepcopy(owner(st, "ST7301"))
    sites = st["run"](raw_db.sites.find({"company_id": user["company_id"]}, {"_id": 0, "id": 1}).to_list(None))
    one = sites[0]["id"]
    user.update(is_owner=False, is_admin=False, assigned_site_ids=[one])
    view = st["run"](party_dues_card.view(user))
    assert all(r["site_id"] == one for t in view["types"] for i in t["individuals"] for r in i["rows"])
    book = st["run"](dues_book.book(user))
    assert view["grand_total"]["dues"] == book["summary"]["dues"]
