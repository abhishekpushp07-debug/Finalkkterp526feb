# Read-only public-URL checks: Total Party Dues card / popup / type popups = Dues & Advance Book (iteration 340 pocket)
import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import login_session  # noqa: E402

BASE = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
BASE = BASE.rstrip("/")

EXPECT = {"JO2026": ("9000000201", 240142.46), "FU1750": ("9017532522", 227873.51),   # FU1750 re-based 2026-12-07: + Rs 30,000 un-billed supplier challan (Kharcha Pocket 2)
          "ST7301": ("9111107301", None), "WA2606": ("9111102606", None)}   # None = a moving test fixture: the card, book and popup must agree with each other
AS_OF = {"FU1750": "2026-12-07"}   # lender interest grows every day (Rs 20.53/day here): the fixed figure is the book as of that day
_S = {}


def sess(code):
    if code not in _S:
        _S[code] = login_session(code, EXPECT[code][0])
    return _S[code]


def get(code, path, **params):
    r = sess(code).get(f"{BASE}{path}", params=params, timeout=120)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


def dues_kpis(data):
    """Find all KPI dicts whose label starts with Dues / Total Dues anywhere in the response."""
    out = {}

    def walk(o):
        if isinstance(o, dict):
            lab = o.get("label") or o.get("title")
            if isinstance(lab, str) and (lab.startswith("Dues —") or lab.startswith("Total Dues")) and "value" in o:
                out[lab] = o
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(data)
    return out


@pytest.mark.parametrize("code", list(EXPECT))
def test_card_equals_book_and_popup(code):
    book = get(code, "/api/dues-advance-book")
    total = get(code, "/api/simple-reports/company/total-party-dues")
    ana = get(code, "/api/simple-reports/company/detailed-analysis")
    kp = dues_kpis(ana)
    print(code, {k: v.get("value") for k, v in kp.items()})
    exp = EXPECT[code][1] if EXPECT[code][1] is not None and code not in AS_OF else book["summary"]["dues"]
    if code in AS_OF:
        assert abs(get(code, "/api/dues-advance-book", date_to=AS_OF[code])["summary"]["dues"] - EXPECT[code][1]) < 0.01
    assert abs(book["summary"]["dues"] - exp) < 0.01, book["summary"]
    assert abs(total["grand_total"]["dues"] - exp) < 0.01, total["grand_total"]
    tot_key = [k for k in kp if k.startswith("Total Dues")]
    assert tot_key, list(kp)
    assert abs(float(kp[tot_key[0]]["value"]) - exp) < 0.01
    book_types = {t["type"]: t["total"]["dues"] for t in book["types"]}
    pop_types = {t["party_type"]: t["subtotal"]["dues"] for t in total["party_types"]}
    print(code, "book", book_types, "popup", pop_types, "adv", total["grand_total"]["advance"])
    for c, d in book_types.items():
        assert abs(pop_types.get(c, 0) - d) < 0.01, (c, d, pop_types.get(c))
    names = [t.get("label", "") for t in total["party_types"]]
    assert not any("salary" in n.lower() and "staff" in n.lower() and "(" in n for n in names), names
    # lender: principal + interest + other = owed
    for t in total["party_types"]:
        for i in t["individuals"]:
            s = i["subtotal"]
            if "principal_due" in s and s["remarks"] == "DUE":
                assert abs(s["principal_due"] + s["interest_due"] + s["other_due"] + s["status"]) < 0.01, i["party_name"]
    # every Dues — type card equals book
    for lab, k in kp.items():
        if lab.startswith("Dues —"):
            code_t = k.get("drilldown_party_type")
            if code_t:
                dd = get(code, "/api/simple-reports/kpi-drilldown", type="dues_by_type", party_type=code_t)
                print(code, lab, k.get("value"), "drill", {x.get("label"): x.get("value") for x in (dd.get("summary_cards") or dd.get("cards") or [])[:6]} if isinstance(dd, dict) else None)
                assert abs(float(k["value"]) - book_types.get(code_t, 0)) < 0.01, (lab, k["value"], book_types.get(code_t))


def test_jo2026_lata_split():
    total = get("JO2026", "/api/simple-reports/company/total-party-dues")
    lata = [i for t in total["party_types"] for i in t["individuals"] if i["party_name"].strip().lower().startswith("lata")]
    assert lata
    s = lata[0]["subtotal"]
    print(s)
    assert abs(s["principal_due"] - 75000) < 0.01 and abs(s["interest_due"] - 1942.46) < 0.01
    assert abs(s["bill_total"] - 102342.46) < 0.01 and abs(s["pay_total"] - 25400) < 0.01
    assert abs(s["status"] + 76942.46) < 0.01


def test_fu1750_hhhh_opening():
    total = get("FU1750", "/api/simple-reports/company/total-party-dues")
    h = [i for t in total["party_types"] for i in t["individuals"] if i["party_name"].strip() == "Hhhh"]
    assert h
    print(h[0]["subtotal"])
    assert abs(h[0]["subtotal"]["status"] + 555) < 0.01 and h[0]["subtotal"]["remarks"] == "DUE"


def test_st7301_supplier_filter():
    total = get("ST7301", "/api/simple-reports/company/total-party-dues", party_types="supplier")
    sup = [t for t in total["party_types"] if t["party_type"] == "supplier"][0]["subtotal"]
    print(sup, total["grand_total"])
    book = [t["total"] for t in get("ST7301", "/api/dues-advance-book", party_types="supplier")["types"] if t["type"] == "supplier"][0]
    assert abs(sup["dues"] - book["dues"]) < 0.01 and abs(sup["advance"] - book["advance"]) < 0.01 and book["challan"] > 0
