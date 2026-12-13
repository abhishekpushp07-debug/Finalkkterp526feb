from pathlib import Path

p = Path('/app/backend/tests/test_ca_book.py')
s = p.read_text()
rep = [
    ('''REPORTS = ["summary", "gst_register", "gst_balance", "tds_balance", "party_payments", "expenses", "salary", "govt", "bank", "loans"]''',
     '''REPORTS = ["summary", "gst_register", "gst_balance", "tds_balance", "tax_credit", "gst_return", "party_payments", "expenses", "salary", "govt", "bank", "loans"]   # + Tax Credit, GST return (1E)'''),
    ('''    def test_left_out_never_reaches_the_book(self, fu_owner, year):
        """P2 commission, P2 money received and PC are left out of Audit, so no report or entry sheet may carry them."""
        text = fu_owner.get(f"{API}/ca-book/reports", params=year).text
        assert "P2 commission" not in text and "P2 money received" not in text and "PC is never" not in text''',
     '''    def test_left_out_never_reaches_the_book(self, fu_owner, year):
        """P2 commission, P2 money received and PC are left out of Audit, so no report or entry sheet may carry them.
        Only the Overview's Bank Book note may name P2 money in bank, to say it is not in this book (Lean Audit Phase 2, 2026-12-06)."""
        import json
        for sec in fu_owner.get(f"{API}/ca-book/reports", params=year).json()["sections"]:
            blocks = sec["blocks"]
            if sec["key"] == "summary":
                note = [f for b in blocks if b.get("type") == "facts" for f in b["items"] if f[0] == "P2 money received in bank"]
                assert all("not in Audit" in f[1] for f in note), note
                blocks = [{**b, "items": [f for f in b["items"] if f[0] not in ("P2 money received in bank", "Bank Book check")]} if b.get("type") == "facts" else b for b in blocks]
            text = json.dumps(blocks)
            assert "P2 commission" not in text and "P2 money received" not in text and "PC is never" not in text, sec["key"]'''),
    ('''    def test_file_is_valid_tally_xml_and_every_voucher_balances(self, owner, year):
        r = owner.get(f"{API}/ca-book/tally/file", params=year)
        assert r.status_code == 200, r.text''',
     '''    def test_file_is_valid_tally_xml_and_every_voucher_balances(self, owner, year):
        """Since 2026-12-10 the Tally file comes only as a numbered batch: the old one-click file says so, and a kept ST7301 batch is checked."""
        old = owner.get(f"{API}/ca-book/tally/file", params=year)
        assert old.status_code == 409 and "numbered batch" in old.text, old.text
        st = login_session("ST7301", "9111107301")
        kept = [b for b in st.get(f"{API}/ca-book/tally/batches").json()["rows"] if b["state"] in ("open", "imported") and b["vouchers"]]
        assert kept
        r = st.get(f"{API}/ca-book/tally/batches/{kept[0]['id']}/file", params={"backup_ok": True})
        assert r.status_code == 200, r.text'''),
]
for old, new in rep:
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)
p.write_text(s)
print("ok")
