# Iteration 227: Employee tracking, Provide Budget, Special Expense, budget range, insights special KPI
from datetime import datetime, timezone, timedelta
import pytest
from pymongo import MongoClient
from dotenv import dotenv_values
from auth_session_helper import login_session, BASE_URL

ENV = dotenv_values("/app/backend/.env")
MDB = MongoClient(ENV["MONGO_URL"].strip('"'))[ENV["DB_NAME"].strip('"')]
JO = "9743828b-698b-4b04-b835-d1aca77e9a74"
FU = "ba520f66-00a8-4cb7-be9f-2a16f3841947"
MEERA = "e3171495-093c-4637-ab7d-a799f4b9b054"
NOTE = "TEST-ITER227"
IST = timezone(timedelta(hours=5, minutes=30))
START = datetime.now(timezone.utc).isoformat()


@pytest.fixture(scope="module")
def fu():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def meera():
    return login_session("JO2026", "9000000202")


@pytest.fixture(scope="module")
def jo_owner():
    return login_session("JO2026", "9000000201")


@pytest.fixture(scope="module")
def neha():
    return login_session("JO2026", "9000000209")


@pytest.fixture(scope="module", autouse=True)
def tracking_rows():
    for d, s in (("2026-11-18", 30000), ("2026-11-19", 5400)):
        MDB.employee_day_time.update_one(
            {"company_id": JO, "user_id": MEERA, "date": d},
            {"$set": {"seconds": s, "first_seen": f"{d}T04:00:00+00:00", "last_seen": f"{d}T12:00:00+00:00",
                      "last_beat_ts": 0, "test_tag": NOTE}}, upsert=True)
    yield
    # cleanup: only rows this module created (tracking test days + today's heartbeats, TEST-ITER227 specials, Provide Budget audit)
    days = ["2026-11-18", "2026-11-19", datetime.now(IST).date().isoformat()]
    MDB.employee_day_time.delete_many({"company_id": JO, "user_id": MEERA, "date": {"$in": days}})
    MDB.employee_screen_time.delete_many({"company_id": JO, "user_id": MEERA, "date": {"$in": days}})
    if TestBudget.created:
        MDB.special_expenses.delete_many({"company_id": FU, "id": {"$in": TestBudget.created}})
    orig = getattr(TestBudget, "orig", None)
    if orig:
        MDB.budget_audit.delete_many({"company_id": FU, "reason": "Provide Budget", "changed_at": {"$gte": START},
                                      "monthly_budget_id": {"$in": [r["id"] for r in MDB.monthly_budgets.find({"company_id": FU, "category_id": orig[0], "month": "2026-11-01"}, {"id": 1})]}})


# --- Employee tracking ---
class TestTracking:
    def test_meera_summary_forbidden(self, meera):
        r = meera.get(f"{BASE_URL}/api/employee-tracking/summary", params={"date_from": "2026-11-16", "date_to": "2026-11-20"})
        assert r.status_code == 403

    def test_meera_checks_forbidden(self, meera):
        r = meera.get(f"{BASE_URL}/api/employee-tracking/checks", params={"user_id": MEERA, "day": "2026-11-19"})
        assert r.status_code == 403

    def test_meera_me(self, meera):
        r = meera.get(f"{BASE_URL}/api/employee-tracking/me", params={"date_from": "2026-11-15", "date_to": "2026-11-20"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["tracked"] is True and d["employee"]["user_id"] == MEERA
        days = {x["date"]: x for x in d["employee"]["days"]}
        assert days["2026-11-19"]["status"] == "short" and days["2026-11-19"]["alert"] is True
        assert days["2026-11-18"]["status"] == "ok" and days["2026-11-18"]["alert"] is False
        # Today is "live" (or "sunday"), whatever the calendar says on the day the test runs.
        today = datetime.now(IST).date()
        r = meera.get(f"{BASE_URL}/api/employee-tracking/me", params={"date_from": today.isoformat(), "date_to": today.isoformat()})
        assert r.status_code == 200, r.text
        now = {x["date"]: x for x in r.json()["employee"]["days"]}[today.isoformat()]
        assert now["status"] == ("sunday" if today.weekday() == 6 else "live")
        for field in ("entries_made", "entries_changed", "errors_found", "errors_fixed", "idle_count", "idle_seconds", "timeline"):
            assert field in now, field
        print("tracking_started_on", d["tracking_started_on"], "days", list(days))

    def test_owner_me_untracked(self, fu):
        r = fu.get(f"{BASE_URL}/api/employee-tracking/me", params={"date_from": "2026-11-20", "date_to": "2026-11-20"})
        assert r.status_code == 200 and r.json()["tracked"] is False

    def test_owner_summary(self, jo_owner):
        r = jo_owner.get(f"{BASE_URL}/api/employee-tracking/summary", params={"date_from": "2026-11-15", "date_to": "2026-11-20"})
        assert r.status_code == 200, r.text
        d = r.json()
        m = next(e for e in d["employees"] if e["user_id"] == MEERA)
        days = {x["date"]: x for x in m["days"]}
        assert days["2026-11-19"]["alert"] is True
        if "2026-11-15" in days:
            assert days["2026-11-15"]["status"] == "sunday" and not days["2026-11-15"]["alert"]
        assert d["totals"]["employees"] >= 1

    def test_summary_bad_range(self, jo_owner):
        r = jo_owner.get(f"{BASE_URL}/api/employee-tracking/summary", params={"date_from": "2026-11-20", "date_to": "2026-11-10"})
        assert r.status_code == 400

    def test_heartbeat_wallclock_cap(self, meera):
        body = {"screens": [{"screen": "/bills", "seconds": 60}]}
        r1 = meera.post(f"{BASE_URL}/api/employee-tracking/heartbeat", json=body)
        r2 = meera.post(f"{BASE_URL}/api/employee-tracking/heartbeat", json=body)
        assert r1.status_code == 200 and r2.status_code == 200
        print("counted", r1.json(), r2.json())
        assert r2.json()["counted"] <= 10

    def test_owner_heartbeat_zero(self, fu):
        r = fu.post(f"{BASE_URL}/api/employee-tracking/heartbeat", json={"screens": [{"screen": "/", "seconds": 30}]})
        assert r.status_code == 200 and r.json()["counted"] == 0

    def test_heartbeat_validation(self, meera):
        r = meera.post(f"{BASE_URL}/api/employee-tracking/heartbeat", json={"screens": [{"screen": "/", "seconds": 9999}]})
        assert r.status_code == 422


# --- Budget: provide budget, range, special expense ---
class TestBudget:
    created = []

    def test_categories_and_bulk(self, fu):
        r = fu.get(f"{BASE_URL}/api/budget/monthly", params={"month": "2026-11-01"})
        assert r.status_code == 200, r.text
        rows = r.json().get("budgets") or r.json().get("rows") or []
        assert rows, r.json().keys()
        row = rows[0]
        cid, old = row["category_id"], row.get("budget_amount", 0) or 0
        TestBudget.orig = (cid, old, row.get("id"))
        r = fu.put(f"{BASE_URL}/api/budget/monthly/bulk", json={"month": "2026-11-01", "rows": [{"category_id": cid, "budget_amount": old + 1234}]})
        assert r.status_code == 200, r.text
        assert r.json()["updated_rows"] == 1
        r = fu.get(f"{BASE_URL}/api/budget/monthly", params={"month": "2026-11-01"})
        rows = r.json().get("budgets") or r.json().get("rows")
        assert next(x for x in rows if x["category_id"] == cid)["budget_amount"] == old + 1234
        # restore
        r = fu.put(f"{BASE_URL}/api/budget/monthly/bulk", json={"month": "2026-11-01", "rows": [{"category_id": cid, "budget_amount": old}]})
        assert r.status_code == 200

    def test_special_crud(self, fu):
        r = fu.get(f"{BASE_URL}/api/budget/special-expenses", params={"date_from": "2026-11-01", "date_to": "2026-11-20"})
        assert r.status_code == 200, r.text
        heads = r.json()["heads"]
        names = {h["name"] for h in heads}
        print("manual heads", names)
        # Owner 2026-11-28: every head is offered; the automatic ones are marked and need a note.
        auto = {h["name"] for h in heads if h["auto"]}
        assert {"Daily Kharch", "PC", "Salaries", "P2 Commissions"} <= auto and "Land" in names - auto and len(names - auto) >= 6
        head = next(h["id"] for h in heads if not h["auto"])
        TestBudget.head = head
        r = fu.post(f"{BASE_URL}/api/budget/special-expenses", json={"expense_date": "2026-11-19", "category_id": head, "amount": 777, "note": NOTE})
        assert r.status_code == 200, r.text
        eid = r.json()["entry"]["id"]
        TestBudget.created.append(eid)
        r = fu.put(f"{BASE_URL}/api/budget/special-expenses/{eid}", json={"expense_date": "2026-11-19", "category_id": head, "amount": 888, "note": NOTE})
        assert r.status_code == 200 and r.json()["entry"]["amount"] == 888
        doc = MDB.special_expenses.find_one({"id": eid})
        assert doc["amount"] == 888 and len(doc["history"]) == 1
        # range shows special only in special column
        r = fu.get(f"{BASE_URL}/api/budget/range", params={"date_from": "2026-11-01", "date_to": "2026-11-20"})
        assert r.status_code == 200, r.text
        row = next(x for x in r.json()["rows"] if x["category_id"] == head)
        assert row["special_expense"] >= 888 and row["auto_spent"] == 0
        assert row["total_with_special"] == row["auto_spent"] + row["special_expense"]
        # second entry to remove
        r = fu.post(f"{BASE_URL}/api/budget/special-expenses", json={"expense_date": "2026-11-20", "category_id": head, "amount": 5, "note": NOTE})
        eid2 = r.json()["entry"]["id"]
        TestBudget.created.append(eid2)
        r = fu.delete(f"{BASE_URL}/api/budget/special-expenses/{eid2}")
        assert r.status_code == 200
        assert MDB.special_expenses.find_one({"id": eid2})["status"] == "removed"
        r = fu.get(f"{BASE_URL}/api/budget/special-expenses", params={"date_from": "2026-11-01", "date_to": "2026-11-20"})
        assert eid2 not in [e["id"] for e in r.json()["entries"]]

    def test_special_future_400(self, fu):
        r = fu.post(f"{BASE_URL}/api/budget/special-expenses", json={"expense_date": (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30, days=1)).date().isoformat(), "category_id": TestBudget.head, "amount": 5, "note": NOTE})
        assert r.status_code == 400

    def test_special_auto_head_400(self, fu):
        cats = fu.get(f"{BASE_URL}/api/budget/categories").json()["categories"]
        auto = next(c for c in cats if c["name"].lower().startswith("daily kharch"))
        # Owner 2026-11-28: an automatic head takes old hand-typed spend too, but only with a note.
        r = fu.post(f"{BASE_URL}/api/budget/special-expenses", json={"expense_date": "2026-11-19", "category_id": auto["id"], "amount": 5, "note": "  "})
        assert r.status_code == 400 and "note zaroori" in r.text, r.text

    def test_special_site_scoped_403(self):
        s = login_session("FU1750", "9017532602")
        r = s.post(f"{BASE_URL}/api/budget/special-expenses", json={"expense_date": "2026-11-19", "category_id": TestBudget.head, "amount": 5, "note": NOTE})
        assert r.status_code == 403, r.text

    def test_special_meera_403(self, meera):
        r = meera.get(f"{BASE_URL}/api/budget/special-expenses", params={"date_from": "2026-11-01", "date_to": "2026-11-20"})
        assert r.status_code == 403
        r = meera.post(f"{BASE_URL}/api/budget/special-expenses", json={"expense_date": "2026-11-19", "category_id": "x", "amount": 5, "note": NOTE})
        assert r.status_code == 403
