# Iter 445: Party Payment "Kis bank se" (1B.1 payment detail last4, 1B.2 ledger paid_from, 1B.3 detailed payments bank filter) - READ ONLY, ST7301
import json
import pytest
from tests.auth_session_helper import BASE_URL, login_session

OWNER = ("ST7301", "9111107301")
CHECKER = ("ST7301", "9111107303")
FY = {"date_from": "2026-04-01", "date_to": "2027-03-31"}
OUT = "/tmp/iter445_api.json"
BANK_PAY = "8f012412-e41a-47fc-b6db-00f245343b48"
CASH_PAY = "4b95d34d-8978-5772-a63c-3a8935901a11"
SUPPLIER = "101cb9b7-5fcb-400c-b10c-8235692b0de5"


def _dump(k, v):
    try:
        d = json.load(open(OUT))
    except Exception:
        d = {}
    d[k] = v
    json.dump(d, open(OUT, "w"), default=str)


@pytest.fixture(scope="module")
def owner():
    return login_session(*OWNER)


@pytest.fixture(scope="module")
def checker():
    return login_session(*CHECKER)


def _all_cards(s, **params):
    cards, page, pages = [], 1, 1
    first = None
    while page <= pages:
        r = s.get(f"{BASE_URL}/api/detailed-reports/payments", params={**FY, **params, "page": page, "limit": 100}, timeout=120)
        assert r.status_code == 200, r.text[:300]
        d = r.json()
        first = first or d
        cards += d.get("cards", [])
        pages = d.get("pages", 1)
        page += 1
    return first, cards


# 1B.1 payment detail: bank payment has last4 only
def test_payment_detail_bank_last4(checker, owner):
    r = owner.get(f"{BASE_URL}/api/payments/{BANK_PAY}", timeout=60)
    assert r.status_code == 200, r.text[:300]
    p = r.json()["payment"]
    rc = checker.get(f"{BASE_URL}/api/checking/payments/{BANK_PAY}/detail", timeout=60)
    assert rc.status_code == 200, rc.text[:300]
    _dump("checker_detail_keys", list(rc.json().keys()))
    assert "9368" in rc.text
    assert p["bank_name"] == "S4T19358 Bank"
    assert p["bank_account_last4"] == "9368"
    banks = owner.get(f"{BASE_URL}/api/bank-accounts", timeout=60).json().get("accounts", [])
    full = [b["account_no"] for b in banks if b["id"] == p["bank_account_id"]][0]
    assert len(str(full)) > 4
    assert str(full) not in json.dumps(p), "full account number leaked"
    assert p["payment_date"].startswith("2026-12-07")
    _dump("bank_pay_keys", sorted(p.keys()))


# 1B.1 cash payment: wallet + UTR, no last4
def test_payment_detail_cash(checker):
    r = checker.get(f"{BASE_URL}/api/checking/payments/{CASH_PAY}/detail", timeout=60)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    p = d.get("payment") or d.get("detail") or d
    assert p.get("is_cash") is True
    assert p.get("cash_wallet_name") == "TEST P9 Office Cash"
    assert p.get("reference_no") == "RZ00048/2026-27"
    assert "bank_account_last4" not in p


# 1B.2 ledger without paid_from = old payload; with paid_from only adds key on payment rows
def test_ledger_paid_from_additive(owner):
    a = owner.get(f"{BASE_URL}/api/ledgers/{SUPPLIER}", params={"include_links": "true"}, timeout=120).json()
    b = owner.get(f"{BASE_URL}/api/ledgers/{SUPPLIER}", params={"include_links": "true", "paid_from": "true"}, timeout=120).json()
    assert "paid_from" not in json.dumps(a)
    ea, eb = a["entries"], b["entries"]
    assert len(ea) == len(eb)
    pay_rows = 0
    for x, y in zip(ea, eb):
        y2 = dict(y)
        pf = y2.pop("paid_from", None)
        assert x == y2
        if pf:
            assert y["entity_type"] == "payment"
            pay_rows += 1
        if y.get("entity_type") == "payment":
            assert pf, f"payment row without paid_from {y.get('row_id')}"
    for k in a:
        if k != "entries":
            assert a[k] == b[k], k
    _dump("supplier_pay_rows", pay_rows)
    _dump("supplier_sample", [e.get("paid_from") for e in eb if e.get("paid_from")][:5])
    assert pay_rows == 24


# 1B.2 staff / lender / subcontractor ledgers get paid_from on payment rows
@pytest.mark.parametrize("ptype", ["staff", "lender", "subcontractor"])
def test_other_party_types(owner, ptype):
    parties = owner.get(f"{BASE_URL}/api/detailed-reports/filter-options/party-types", params={"party_type": ptype}, timeout=60).json().get("parties", [])
    assert parties, f"no {ptype} parties"
    found = None
    for p in parties[:25]:
        r = owner.get(f"{BASE_URL}/api/ledgers/{p['id']}", params={"paid_from": "true"}, timeout=120)
        if r.status_code != 200:
            continue
        rows = [e for e in r.json().get("entries", []) if e.get("entity_type") == "payment"]
        if rows:
            missing = [e.get("row_id") for e in rows if not e.get("paid_from")]
            found = {"id": p["id"], "name": p.get("name"), "rows": len(rows), "missing": missing, "sample": rows[0].get("paid_from")}
            break
    _dump(f"ledger_{ptype}", found)
    assert found, f"no {ptype} ledger with payment rows"
    assert not found["missing"]


# 1B.3 detailed payments: FY totals, by_bank sums, two-bank filter count = sum
def test_detailed_payments_bank_filter(owner):
    first, cards = _all_cards(owner)
    s = first["summary"]
    by_bank = s.get("by_bank", [])
    _dump("summary", {k: v for k, v in s.items() if not isinstance(v, list)})
    _dump("by_bank", by_bank)
    _dump("total", first.get("total"))
    assert abs(sum(b["amount"] for b in by_bank) - s["net_paid_amount"]) < 0.01
    assert sum(b["count"] for b in by_bank) == first.get("total", len(cards))
    banks = owner.get(f"{BASE_URL}/api/bank-accounts", timeout=60).json().get("accounts", [])
    counts = {}
    for b in banks:
        f, c = _all_cards(owner, bank_ids=b["id"])
        counts[b["id"]] = (f.get("total"), f["summary"]["net_paid_amount"], len(c))
    _dump("per_bank", {b["id"]: [b.get("bank_name"), str(b.get("account_no"))[-4:], counts[b["id"]]] for b in banks})
    with_rows = [k for k, v in counts.items() if v[0]]
    assert len(with_rows) >= 1
    pick = (with_rows + [k for k in counts if k not in with_rows])[:2]
    f2, c2 = _all_cards(owner, bank_ids=",".join(pick))
    assert f2["total"] == sum(counts[k][0] for k in pick)
    assert abs(f2["summary"]["net_paid_amount"] - sum(counts[k][1] for k in pick)) < 0.01
    _dump("two_bank", {"pick": pick, "total": f2["total"], "amt": f2["summary"]["net_paid_amount"]})


# Regression: party type and mode filters still work
def test_mode_and_party_type_filters(owner):
    fc, _ = _all_cards(owner, payment_modes="cash")
    fb, _ = _all_cards(owner, payment_modes="bank")
    fa, _ = _all_cards(owner)
    _dump("modes", {"cash": fc["total"], "bank": fb["total"], "all": fa["total"]})
    assert fc["total"] + fb["total"] == fa["total"]
    fs, cs = _all_cards(owner, party_types="supplier")
    assert fs["total"] > 0 and fs["total"] <= fa["total"]


# Regression: bills/challans/salary detailed reports still 200, no by_bank
@pytest.mark.parametrize("ep", ["bills", "challans", "salary-payments"])
def test_other_detailed(owner, ep):
    r = owner.get(f"{BASE_URL}/api/detailed-reports/{ep}", params={**FY, "page": 1, "limit": 25}, timeout=120)
    assert r.status_code == 200, r.text[:300]
    assert "by_bank" not in (r.json().get("summary") or {})
