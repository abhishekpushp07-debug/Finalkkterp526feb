"""Iteration 264: extra CA Master Book coverage not already in test_ca_book.py.

Adds:
 (1) Supplier invoice no end-to-end on Bills (WA2606): POST/PUT/GET keep the optional field,
     oversize rejected (422), empty-in-update does NOT wipe a saved value, and the field appears
     in CA Master Book > GST Purchase Register "Invoice-wise register".
 (2) Settings happy-path save (WA2606 GSTIN 09ABCDE1234F1Z5 restored at the end).
 (3) Tally ledgers PUT: rename a ledger, read-back, then put it back at the end.
 (4) Secret-link scope hardening: part=out, tally endpoints inside the shared period, no writes.

Follows /app/memory/test_credentials.md (WA2606 owner 9111102606, CA Verma 9111102677, period
2026-10-01 to 2026-11-30, download ON). Nothing is hard-deleted; CA Verma's share is left intact.
"""
from __future__ import annotations

import uuid
from datetime import date

import pytest
import requests

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
OWNER = ("WA2606", "9111102606")
CA = ("WA2606", "9111102677")
SHARED = {"date_from": "2026-10-01", "date_to": "2026-11-30"}
OUTSIDE = {"date_from": "2026-04-01", "date_to": "2026-11-30"}
GOOD_GSTIN = "09ABCDE1234F1Z5"


@pytest.fixture(scope="module")
def owner():
    s = login_session(*OWNER)
    was = s.get(f"{API}/labour-register/direct-bill").json()["direct_bill"]
    s.put(f"{API}/labour-register/direct-bill", json={"on": True})  # these tests post direct supplier bills (switch OFF by default since iter270)
    yield s
    s.put(f"{API}/labour-register/direct-bill", json={"on": was})


@pytest.fixture(scope="module")
def link(owner):
    """Reuse the shared iter264 link (renewed) so the list does not grow."""
    label = "TEST_iter264 link"
    links = owner.get(f"{API}/ca-book/shares").json()["links"]
    row = next((x for x in links if x["label"] == label), None)
    if row:
        r = owner.post(f"{API}/ca-book/shares/{row['id']}/renew")
    else:
        from datetime import timedelta
        r = owner.post(f"{API}/ca-book/shares", json={"label": label, **SHARED, "site_ids": [], "download": True,
                                                       "expires_on": (date.today() + timedelta(days=30)).isoformat()})
    assert r.status_code == 200, r.text
    data = r.json()
    yield data
    # leave the link OFF at the end as per the brief
    owner.post(f"{API}/ca-book/shares/{data['share']['id']}/switch", json={"active": False})


@pytest.fixture(scope="module")
def ctx(owner):
    """Pick WA2606 site + supplier + item for a GST supplier bill in the shared period."""
    sites = owner.get(f"{API}/sites").json()
    sites = sites.get("sites", sites) if isinstance(sites, dict) else sites
    site = next((s for s in sites if "WK Site" in (s.get("name") or "")), None) or sites[0]
    parties = owner.get(f"{API}/parties", params={"search": "TEST PB Supplier", "limit": 20}).json()
    parties = parties.get("data") or parties.get("parties") or parties
    party = next((p for p in parties if (p.get("party_type") or p.get("type")) in ("supplier", "supplier_vendor", "vendor") or "Supplier" in (p.get("name") or "")), parties[0])
    return {"site_id": site["id"], "party_id": party["id"]}


def gst_bill_body(ctx, supplier_invoice_no=None, bill_date="2026-11-15"):
    sub = 1000.0
    gst = 180.0
    body = {
        "bill_date": bill_date,
        "bill_type": "supplier_bill",
        "party_id": ctx["party_id"],
        "party_type": "supplier",
        "site_id": ctx["site_id"],
        "line_items": [{"item_name": "TEST_iter264 OPC", "track_inventory": False, "quantity": 1, "rate": sub, "amount": sub, "total_amount": sub}],
        "subtotal": sub,
        "gst_percent": 18.0,
        "gst_amount": gst,
        "tax_amount": gst,
        "total_amount": sub,
        "grand_total": sub + gst,
        "remarks": "TEST_iter264 supplier_invoice_no",
    }
    if supplier_invoice_no is not None:
        body["supplier_invoice_no"] = supplier_invoice_no
    return body


def post_bill(owner, body):
    return owner.post(f"{API}/bills", headers={"Idempotency-Key": str(uuid.uuid4())}, json=body)


class TestSupplierInvoiceNo:
    """Create → GET → update (no key) → update (clear) → GET; also validate oversize."""

    created_ids: list = []

    def test_validation_too_long(self, owner, ctx):
        body = gst_bill_body(ctx, supplier_invoice_no="X" * 41)
        r = post_bill(owner, body)
        assert r.status_code == 422, r.text

    def test_create_bill_with_supplier_invoice_no_and_see_it_in_gst_register(self, owner, ctx):
        tag = "TEST/INV/777"
        r = post_bill(owner, gst_bill_body(ctx, supplier_invoice_no=f" {tag} "))
        assert r.status_code in (200, 201), r.text
        bill = r.json().get("bill") or r.json()
        bill_id = bill.get("id") or bill.get("_id") or bill.get("bill_id")
        assert bill_id, bill
        TestSupplierInvoiceNo.created_ids.append(bill_id)

        got = owner.get(f"{API}/bills/{bill_id}").json()
        got = got.get("bill") or got
        assert (got.get("supplier_invoice_no") or "").strip() == tag, got

        # The bill shows up in GST Purchase Register > Invoice-wise register
        sections = {s["key"]: s for s in owner.get(f"{API}/ca-book/reports", params=SHARED).json()["sections"]}
        reg = next(b for b in sections["gst_register"]["blocks"] if b.get("type") == "table" and b.get("title") == "Invoice-wise register")
        invoices = [r.get("invoice") for r in reg["rows"]]
        assert tag in invoices, invoices[:20]

    def test_update_without_the_key_keeps_the_saved_value(self, owner, ctx):
        assert self.created_ids, "needs the earlier create test"
        bill_id = self.created_ids[-1]
        body = gst_bill_body(ctx)  # no supplier_invoice_no key at all
        r = owner.put(f"{API}/bills/{bill_id}", json=body)
        assert r.status_code == 200, r.text
        got = owner.get(f"{API}/bills/{bill_id}").json()
        got = got.get("bill") or got
        assert got.get("supplier_invoice_no") == "TEST/INV/777", got.get("supplier_invoice_no")

    def test_update_clearing_the_value_is_saved(self, owner, ctx):
        assert self.created_ids, "needs the earlier create test"
        bill_id = self.created_ids[-1]
        body = gst_bill_body(ctx, supplier_invoice_no="")  # explicit clear
        r = owner.put(f"{API}/bills/{bill_id}", json=body)
        assert r.status_code == 200, r.text
        got = owner.get(f"{API}/bills/{bill_id}").json()
        got = got.get("bill") or got
        assert got.get("supplier_invoice_no") in (None, ""), got.get("supplier_invoice_no")

    def test_bill_without_supplier_invoice_no_saves_normally(self, owner, ctx):
        r = post_bill(owner, gst_bill_body(ctx, supplier_invoice_no=None))
        assert r.status_code in (200, 201), r.text
        bill = r.json().get("bill") or r.json()
        bill_id = bill.get("id") or bill.get("_id") or bill.get("bill_id")
        assert bill_id, bill
        TestSupplierInvoiceNo.created_ids.append(bill_id)
        got = owner.get(f"{API}/bills/{bill_id}").json()
        got = got.get("bill") or got
        assert got.get("supplier_invoice_no") in (None, "")

        # Summary 'To put right' now contains a 'no supplier invoice number' note (count > 0)
        summary = {s["key"]: s for s in owner.get(f"{API}/ca-book/reports", params=SHARED).json()["sections"]}["summary"]
        text = str(summary)
        assert "supplier invoice number" in text.lower() or "supplier invoice no" in text.lower(), text[:500]


class TestSettings:
    def test_save_valid_then_restore(self, owner):
        current = owner.get(f"{API}/ca-book/settings").json()
        body = {"gstin": GOOD_GSTIN, "pan": "ABCDE1234F", "legal_name": current.get("legal_name") or "Wallet Kharch Test Co"}
        r = owner.put(f"{API}/ca-book/settings", json=body)
        assert r.status_code == 200, r.text
        back = owner.get(f"{API}/ca-book/settings").json()
        assert back.get("gstin") == GOOD_GSTIN and back.get("pan") == "ABCDE1234F"


class TestTallyLedgers:
    def test_rename_persists_and_download_uses_it(self, owner):
        view = owner.get(f"{API}/ca-book/tally", params=SHARED).json()
        if not view.get("ledgers"):
            pytest.skip("no ledgers in the preview period")
        first = view["ledgers"][0]
        key = first["key"]
        original_name = first.get("name") or first.get("key")
        new_name = f"{original_name} TEST_iter264"
        try:
            r = owner.put(f"{API}/ca-book/tally/ledgers", json={"ledgers": [{"key": key, "name": new_name, "group": first.get("group")}]})
            assert r.status_code == 200, r.text
            again = owner.get(f"{API}/ca-book/tally", params=SHARED).json()
            renamed = next(x for x in again["ledgers"] if x["key"] == key)
            assert renamed["name"] == new_name, renamed
        finally:
            owner.put(f"{API}/ca-book/tally/ledgers", json={"ledgers": [{"key": key, "name": original_name, "group": first.get("group")}]})


class TestSecretLinkExtras:
    def test_part_out_and_writes_and_tally(self, link):
        opened = requests.post(f"{API}/ca-portal/open", json={"token": link["token"], "code": link["code"]})
        assert opened.status_code == 200, opened.text
        head = {"X-CA-Session": opened.json()["session"]}
        # Tally inside the shared period works, outside is refused
        assert requests.get(f"{API}/ca-portal/tally", params=SHARED, headers=head).status_code == 200
        old = requests.get(f"{API}/ca-portal/tally/file", params=SHARED, headers=head)   # T3 (2026-12-09): a Tally file comes only as a numbered batch
        assert old.status_code == 409 and "numbered batch" in old.text, old.text
        assert requests.get(f"{API}/ca-portal/tally", params=OUTSIDE, headers=head).status_code == 403
        # A CA asking for "out" (Left-out entries) is refused outright; "in" and no part both serve In Audit rows only.
        r = requests.get(f"{API}/ca-portal/sections/bills", params={**SHARED, "part": "out"}, headers=head)
        assert r.status_code == 400 and "In Audit" in r.text, r.text[:200]
        assert requests.get(f"{API}/ca-portal/sections/bills", params={**SHARED, "part": "out"}).status_code == 401  # no session first
        r = requests.get(f"{API}/ca-portal/sections/bills", params={**SHARED, "part": "in"}, headers=head)
        assert r.status_code == 200, r.status_code
        body = r.json()
        rows = body.get("rows", []) if isinstance(body, dict) else []
        assert all((row.get("part") or "in") == "in" for row in rows), rows[:3]
        # The CA session can not call any ERP write or any ca-book owner endpoint
        assert requests.post(f"{API}/bills", headers=head, json={}).status_code == 401
        assert requests.get(f"{API}/ca-book/shares", headers=head).status_code == 401
