from pathlib import Path

p = Path('/app/backend/tests/test_salary_tds_ca_iter330.py')
s = p.read_text()
rep = [
    ('''            "balanced": tally["balanced"], "tally_ledgers": {x["name"] for x in tally["ledgers"]}}''',
     '''            "balanced": tally["balanced"], "tally_ledgers": {x["name"] for x in tally["ledgers"]},
            "tally_off": [x for x in tally["skipped"] if x["ref"] == REF and "band hai" in x["reason"]]}   # Tally section switches (2026-12-10): an off section is skipped with the reason'''),
    ('''    assert moved(c, d, ("paid_bank", "audit_net", "book_net", "audit_deposited", "ca_deposited", "ca_due", "reg_deposited", "reg_due", "tally_vouchers", "tally_debit",
                        "tally_credit", "tally_skipped")) == (900, -900, -900, 900, 900, -900, 900, -900, 1, 900, 900, 0)''',
     '''    tally = (0, 0, 0, 1) if d["tally_off"] else (1, 900, 900, 0)
    assert moved(c, d, ("paid_bank", "audit_net", "book_net", "audit_deposited", "ca_deposited", "ca_due", "reg_deposited", "reg_due", "tally_vouchers", "tally_debit",
                        "tally_credit", "tally_skipped")) == (900, -900, -900, 900, 900, -900, 900, -900) + tally
    assert [x["amount"] for x in d["tally_off"]] in ([], [900])'''),
    ('''def test_tally_voucher_debits_salary_and_credits_the_bank(st):
    text, legs = voucher(st, S["dep"]["id"])''',
     '''def test_tally_voucher_debits_salary_and_credits_the_bank(st):
    if S["deposited"]["tally_off"]:
        assert S["dep"]["id"] not in zipfile.ZipFile(io.BytesIO(get(st, "/ca-book/tally/file").content)).read("2_Tally_Vouchers.xml").decode()
        return
    text, legs = voucher(st, S["dep"]["id"])'''),
    ('''                          "tally_vouchers", "tally_skipped")) == (-900, 900, 900, 0, -900, -900, 900, -900, 900, 1, 0)''',
     '''                          "tally_vouchers", "tally_skipped")) == (-900, 900, 900, 0, -900, -900, 900, -900, 900) + ((0, 1) if d["tally_off"] else (1, 0))'''),
    ('''    text, legs = voucher(st, undo["id"])
    assert 'VCHTYPE="Receipt"' in text''',
     '''    if d["tally_off"]:
        assert sorted(x["amount"] for x in now["tally_off"]) == [-900, 900]
        return
    text, legs = voucher(st, undo["id"])
    assert 'VCHTYPE="Receipt"' in text'''),
]
for old, new in rep:
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)
p.write_text(s)
print("ok")
