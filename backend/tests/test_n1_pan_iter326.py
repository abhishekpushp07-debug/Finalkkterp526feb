"""Pocket N1 (2026-11-29): PAN can be written in every Individual form; a staff's PAN is saved on the staff's own Individual.
Real HTTP, ST7301 only. TEST staff are made inactive at the end; TEST individuals are made inactive (never deleted)."""
import datetime

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%d%H%M%S")
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
MADE_STAFF, MADE_PARTIES = [], []


@pytest.fixture(scope="module")
def owner():
    session = login_session("ST7301", "9111107301")
    yield session
    for staff_id in MADE_STAFF:
        session.put(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", json={"status": "inactive"}, timeout=60)
    for party_id in MADE_PARTIES:
        party = session.get(f"{BASE_URL}/api/parties/{party_id}", timeout=60).json()["party"]
        if party.get("status") == "active":
            session.patch(f"{BASE_URL}/api/parties/{party_id}/status", timeout=60)


def staff_body(name, **extra):
    return {"name": f"TEST N1 {name} {TAG}", "designation": "Supervisor", "salary_type": "monthly", "base_salary": 20000,
            "joining_date": "2026-01-01", "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}], **extra}


def make_staff(owner, name, **extra):
    r = owner.post(f"{BASE_URL}/api/salary-v2/staff", json=staff_body(name, **extra), timeout=60)
    assert r.status_code == 200, r.text
    staff = r.json()["staff"]
    MADE_STAFF.append(staff["id"])
    MADE_PARTIES.append(staff["masters_party_id"])
    return staff


def party_of(owner, staff):
    return owner.get(f"{BASE_URL}/api/parties/{staff['masters_party_id']}", timeout=60).json()["party"]


def listed(owner, staff_id):
    rows = owner.get(f"{BASE_URL}/api/salary-v2/staff", params={"status": ""}, timeout=60).json()["staff"]
    return next(row for row in rows if row["id"] == staff_id)


def test_staff_pan_is_saved_on_the_individual(owner):
    staff = make_staff(owner, "With", pan=" abcde1234f ")
    assert staff["pan"] == "ABCDE1234F"
    assert party_of(owner, staff)["pan"] == "ABCDE1234F"
    assert listed(owner, staff["id"])["pan"] == "ABCDE1234F"
    assert owner.get(f"{BASE_URL}/api/salary-v2/staff/{staff['id']}", timeout=60).json()["staff"]["pan"] == "ABCDE1234F"


def test_staff_without_pan_is_like_before(owner):
    staff = make_staff(owner, "None")
    assert staff["pan"] == ""
    assert "pan" not in party_of(owner, staff)
    assert listed(owner, staff["id"])["pan"] == ""


def test_wrong_pan_saves_nothing(owner):
    name = f"TEST N1 Wrong {TAG}"
    before = owner.get(f"{BASE_URL}/api/salary-v2/staff", params={"status": "", "search": name}, timeout=60).json()["total"]
    r = owner.post(f"{BASE_URL}/api/salary-v2/staff", json=staff_body("Wrong", pan="ABCD1234F"), timeout=60)
    assert r.status_code == 400 and "PAN" in r.json()["detail"], r.text
    assert owner.get(f"{BASE_URL}/api/salary-v2/staff", params={"status": "", "search": name}, timeout=60).json()["total"] == before
    people = owner.get(f"{BASE_URL}/api/parties", params={"party_type": "staff", "search": name}, timeout=60).json()["data"]
    assert people == []


def test_edit_changes_clears_and_leaves_alone(owner):
    staff = make_staff(owner, "Edit", pan="AAAPL1234C")
    url = f"{BASE_URL}/api/salary-v2/staff/{staff['id']}"
    assert owner.put(url, json={"designation": "Engineer"}, timeout=60).status_code == 200      # PAN not sent: stays
    assert party_of(owner, staff)["pan"] == "AAAPL1234C"
    assert owner.put(url, json={"pan": "bbbpl5678d"}, timeout=60).status_code == 200
    assert party_of(owner, staff)["pan"] == "BBBPL5678D"
    bad = owner.put(url, json={"pan": "12345"}, timeout=60)
    assert bad.status_code == 400 and party_of(owner, staff)["pan"] == "BBBPL5678D"
    assert owner.put(url, json={"pan": ""}, timeout=60).status_code == 200                        # cleared on purpose
    assert party_of(owner, staff)["pan"] == ""
    record = owner.get(f"{BASE_URL}/api/salary-v2/staff/{staff['id']}", timeout=60).json()["staff"]
    assert record["designation"] == "Engineer" and record["pan"] == ""
    stored = listed(owner, staff["id"])
    assert set(stored) >= {"name", "base_salary", "site_allocations"}


def test_pan_change_is_in_the_individuals_history(owner):
    staff = make_staff(owner, "History", pan="CCCPL1234E")
    owner.put(f"{BASE_URL}/api/salary-v2/staff/{staff['id']}", json={"pan": "DDDPL1234F"}, timeout=60)
    r = owner.get(f"{BASE_URL}/api/global-audit/record", params={"module": "parties", "record_id": staff["masters_party_id"]}, timeout=60)
    assert r.status_code == 200, r.text
    assert "DDDPL1234F" in str(r.json())


def test_every_individual_type_takes_a_pan(owner):
    types = [t["code"] for t in owner.get(f"{BASE_URL}/api/party-types", timeout=60).json()["party_types"] if t.get("is_active", True)]
    assert {"supplier", "staff"} <= set(types)
    for i, code in enumerate(types):
        pan = f"ZZ{'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[i % 26]}PT{1000 + i}K"
        r = owner.post(f"{BASE_URL}/api/parties", json={"party_type": code, "name": f"TEST N1 {code} {TAG}", "pan": pan,
                                                          "opening_balance": 0, "opening_balance_type": "cr"}, timeout=60)
        if code == "tax_office":   # Owner plan 1E: its two offices are made by SitePe itself, never by hand
            assert r.status_code == 409 and "apne aap" in r.text, r.text
            continue
        assert r.status_code == 200, f"{code}: {r.text}"
        party = r.json()["party"]
        MADE_PARTIES.append(party["id"])
        assert party["pan"] == pan and party["party_type"] == code
    wrong = owner.post(f"{BASE_URL}/api/parties", json={"party_type": types[0], "name": f"TEST N1 bad {TAG}", "pan": "NOTAPAN",
                                                          "opening_balance": 0, "opening_balance_type": "cr"}, timeout=60)
    assert wrong.status_code == 400
