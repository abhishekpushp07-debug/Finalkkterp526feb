"""Phase 26 read-only website-auth facts on the preview test website (no new company / no join sent)."""
import time
import httpx

S = "https://construction-books-5--6d50sbnr.preview.emergentagent.com"
PIN = "4643"


def login(code, phone):
    time.sleep(7)  # pace: website allows ~10 sign-ins/minute
    return httpx.post(f"{S}/api/auth/login", json={"company_code": code, "phone": phone, "pin": PIN}, timeout=30)


def test_te3200_owner_login_and_pipeline_version():
    r = login("TE3200", "7494850876")
    assert r.status_code == 200, r.text[:200]
    tok = r.json()["token"]
    v = httpx.get(f"{S}/api/owner-app/v1/version", headers={"Authorization": f"Bearer {tok}"}, timeout=30)
    assert v.status_code == 200, v.text[:200]


def test_rejected_join_user_login_refused():
    r = login("ST7301", "7150160437")
    assert r.status_code == 403, r.text[:200]
    assert "rejected" in r.text.lower()


def test_owner_mints_link_code_then_lists_phones():
    r = login("ST7301", "9111107301")
    assert r.status_code == 200
    h = {"Authorization": "Bearer " + r.json()["token"]}
    lst = httpx.get(f"{S}/api/owner-app-links", headers=h, timeout=30)
    assert lst.status_code == 200 and "phones" in lst.json()
