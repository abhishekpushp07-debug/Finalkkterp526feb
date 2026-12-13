from pathlib import Path

p = Path('/app/backend/tests/test_ledger_words_checking_search_iter315.py')
s = p.read_text()
rep = [
    ('''        pays = {p["id"]: p for p in db(lambda: raw_db.payments.find({"company_id": cid}, {"_id": 0, "id": 1, "is_cash": 1, "bank_account_id": 1}).to_list(None))}''',
     '''        pays = {p["id"]: p for p in db(lambda: raw_db.payments.find({"company_id": cid}, {"_id": 0, "id": 1, "is_cash": 1, "bank_account_id": 1, "payment_purpose": 1,
                                                                                           "source_module": 1}).to_list(None))}'''),
    ('''                if e.get("type") == "payment" and e.get("credit", 0) > 0 and e["entity_id"] in pays:
                    p = pays[e["entity_id"]]
                    want = "Party cash payment" if p.get("is_cash") else "Party bank payment" if p.get("bank_account_id") else "Party payment"
                    assert e["description"] == want, (code, e["ref_no"], e["description"], want)''',
     '''                if e.get("type") == "payment" and e.get("credit", 0) > 0 and e["entity_id"] in pays and pays[e["entity_id"]].get("source_module") != "deposit_refund":
                    p = pays[e["entity_id"]]
                    want = "Party cash payment" if p.get("is_cash") else "Party bank payment" if p.get("bank_account_id") else "Party payment"
                    words = {"advance": [" · Advance"], "deposit": [" · Jama ("]}.get(p.get("payment_purpose"), [""])[0]   # Phase 2.1a (2026-12-07): the purpose follows
                    assert e["description"] == want + words or (words.endswith("(") and e["description"].startswith(want + words)), (code, e["ref_no"], e["description"], want)'''),
    ('''    assert len(plain["entries"]) == 500 and plain["capped"]["payments"] > 500''',
     '''    waiting = [e for e in plain["entries"] if e["checked_status"] == "unchecked"]   # 2nd Opinion (flagged) entries are always listed on top of the 500
    assert len(waiting) == 500 and plain["capped"]["payments"] > 500'''),
    ('''    newest = db(lambda: raw_db.payments.find(WAITING, {"_id": 0, "id": 1, "party_id": 1}).sort("created_at", -1).limit(1).to_list(1))[0]
    party = db(lambda: raw_db.parties.find_one({"id": newest["party_id"]}, {"_id": 0, "name": 1}))["name"]''',
     '''    rows = db(lambda: raw_db.payments.find(WAITING, {"_id": 0, "id": 1, "party_id": 1}).sort("created_at", -1).to_list(None))
    many = {pid for pid in {r["party_id"] for r in rows} if sum(r["party_id"] == pid for r in rows) >= 500}   # a party's own list is capped at 500 too
    newest = next(r for r in rows if r["party_id"] not in many)
    party = db(lambda: raw_db.parties.find_one({"id": newest["party_id"]}, {"_id": 0, "name": 1}))["name"]'''),
    ('''    assert len(one["entries"]) == 500 and one["capped"]   # one letter = the normal list (the page filters it itself)''',
     '''    assert sum(e["checked_status"] == "unchecked" for e in one["entries"]) == 500 and one["capped"]   # one letter = the normal list (the page filters it itself)'''),
]
for old, new in rep:
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)
p.write_text(s)
print("ok")
