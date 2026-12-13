"""Phase 6 pipeline contract (read-only): estimate follows sections; missing book -> 404 line.
Uses the e1 linked test phone (device key in env E1_DK) on the Preview test website pipeline."""
import os, httpx, pytest
B = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/owner-app/v1"
DK = os.environ.get("E1_DK")

@pytest.fixture(scope="module")
def tok():
    if not DK: pytest.skip("E1_DK not set")
    r = httpx.post(f"{B}/phone/open", json={"device_key": DK, "pin": "4643"}, timeout=30)
    assert r.status_code == 200, r.text
    return {"authorization": f"Bearer {r.json()['token']}"}

def test_estimate_follows_sections(tok):
    o = httpx.get(f"{B}/universal/options", headers=tok, timeout=60).json()
    st = dict(o["empty_state"])
    st["sections"] = ["status", "summary", "dues"]
    a = httpx.post(f"{B}/universal/estimate", json=st, headers=tok, timeout=60)
    st["sections"] = ["status"]
    b = httpx.post(f"{B}/universal/estimate", json=st, headers=tok, timeout=60)
    assert a.status_code == 200 and b.status_code == 200, (a.text, b.text)
    assert a.json()["pages"] >= b.json()["pages"]

def test_missing_book_404_line(tok):
    r = httpx.get(f"{B}/universal/books/00000000-0000-4000-8000-000000000000/outline", headers=tok, timeout=30)
    assert r.status_code == 404
    assert r.json()["detail"] == "This book is no longer kept. Prepare it again."
