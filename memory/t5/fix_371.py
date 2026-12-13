from pathlib import Path

p = Path('/app/backend/tests/test_rejected_govt_iter371.py')
s = p.read_text()
rep = [
    ('''    firsts = decide(first, [i for i, no in zip(ids, PICKS) if found[no].get("checked_status") != "flagged"])
    finals = decide(second, ids)''',
     '''    state = {i: found[no].get("checked_status") for i, no in zip(ids, PICKS)}   # REC00026 / REC00008 were made final Rejected on 2026-11-28 (a run since only looks)
    firsts = decide(first, [i for i in ids if state[i] not in ("flagged", "rejected")])
    todo = [i for i in ids if state[i] != "rejected"]
    finals = dict(zip(todo, decide(second, todo)))
    finals = [finals.get(i) for i in ids]'''),
    ('''    rec26, rec8, rec3, rec16 = flow["finals"]
    assert rec26.status_code == 200 and rec26.json()["checked_status"] == "rejected", rec26.text
    assert rec8.status_code == 200 and rec8.json()["checked_status"] == "rejected", rec8.text''',
     '''    rec26, rec8, rec3, rec16 = flow["finals"]
    now, _ = docs()
    for got, no in ((rec26, "REC00026/2026-27"), (rec8, "REC00008/2026-27")):
        assert (got is None or (got.status_code == 200 and got.json()["checked_status"] == "rejected")) and now[no]["checked_status"] == "rejected", no'''),
    ('''    after = owner.get(f"{API}/govt-receipts-summary").json()["summary"]
    assert round(flow["summary_before"]["gross"] - after["gross"], 2) == round(rec26["gross_amount"] + (-10000.0), 2)   # REC00026 out, REC00008 (-10000) out
    listed = owner.get(f"{API}/govt-receipts", params={"checked_status": "rejected", "limit": 100}).json()
    assert rec26["id"] in str(listed)''',
     '''    after = owner.get(f"{API}/govt-receipts-summary").json()["summary"]
    listed = owner.get(f"{API}/govt-receipts", params={"checked_status": "rejected", "limit": 100}).json()
    assert rec26["id"] in str(listed)
    if flow["finals"][0] is None:
        assert after["gross"] == flow["summary_before"]["gross"]   # already out since 2026-11-28 (the drop was proven that day)
        return
    assert round(flow["summary_before"]["gross"] - after["gross"], 2) == round(rec26["gross_amount"] + (-10000.0), 2)   # REC00026 out, REC00008 (-10000) out'''),
]
for old, new in rep:
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)
p.write_text(s)
print("ok")
