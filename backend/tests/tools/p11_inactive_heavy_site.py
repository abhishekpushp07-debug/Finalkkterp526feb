"""Pocket 11: a heavy test site is made inactive and active again, and EVERY report the app can answer is read
before, while inactive and after, and compared number by number. Company ST7301 (throwaway), site "S1 Site", public URL.
This check is separate from the app's own "Pehle = Baad" proof: it reads many more reports and compares in its own way.
Writes: only the site's status (inactive, then active again). Ends with the site active. About 6 minutes."""
import collections
import concurrent.futures
import datetime
import json
import os
import re
import sys

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
OUT = f"/app/test_reports/pocket11/heavy_{TAG}.json"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
SITE, NAME = "19d839b6-160b-4059-a39b-fbf5d0488528", "S1 Site"
log = {"tag": TAG, "site": NAME, "steps": [], "fails": [], "seen": {}}

# Not reports: sign-in, platform panels, logs of who did what, files, pick-lists; and this screen itself (it changes by design).
NOT_REPORTS = ("/api/auth", "/api/admin", "/api/ceo", "/api/ci", "/api/cache", "/api/metrics", "/api/health", "/api/livez", "/api/readyz", "/api/service-info", "/api/seed",
               "/api/drive", "/api/employee-tracking", "/api/support", "/api/storage", "/api/saved-filters", "/api/user/", "/api/users", "/api/access-control", "/api/owner-alerts",
               "/api/morning-mail", "/api/global-audit", "/api/audit-logs", "/api/site-inactive", "/api/documents", "/api/permissions", "/api/market", "/api/ca-portal",
               "/api/wallet-access", "/api/checking/audit", "/api/universal-report", "/api/business-commands")
NOT_REPORT_WORDS = re.compile(r"export|/file|excel|pdf|catalog|options|/dropdown/|/helpers/")
# Timings and the by-design site counts: a site moving to "Inactive sites" changes these, never money.
SKIP = {"computed_at", "generated_at", "time_ms", "perf", "elapsed_ms", "timestamp", "db_queries", "checked_at", "meta", "_meta", "active_sites", "inactive_sites",
        "status_segments", "sl_no", "page", "limit", "duration_ms", "cached", "cache", "age_seconds", "revision"}


def note(name, ok, detail=""):
    log["steps"].append({"step": name, "ok": bool(ok), "detail": str(detail)[:1500]})
    if not ok:
        log["fails"].append(name)
    print(("PASS " if ok else "FAIL ") + name + (f" | {str(detail)[:400]}" if detail != "" else ""), flush=True)
    json.dump(log, open(OUT, "w"), indent=1, default=str)


def all_get_routes():
    sys.path.insert(0, "/app/backend")
    os.chdir("/app/backend")
    import server
    return sorted({r.path for r in server.app.routes if "GET" in (getattr(r, "methods", None) or ()) and "{" not in r.path and r.path.startswith("/api/")})


owner, checker = login_session("ST7301", "9111107301"), login_session("ST7301", "9111107303")
HEADS = dict(owner.headers)


def read(spec):
    path, params = spec
    try:
        r = requests.get(BASE_URL + path, params=params, headers=HEADS, timeout=110)
        return spec, r.status_code, (r.json() if r.status_code == 200 and "json" in r.headers.get("content-type", "") else None)
    except Exception as error:
        return spec, f"error {type(error).__name__}", None


def snapshot(specs):
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        return {(path, json.dumps(params, sort_keys=True)): (status, body) for (path, params), status, body in pool.map(read, specs)}


def numbers(value, path="", out=None):
    """Every number of a report, pooled by where it sits (the order of rows does not matter)."""
    out = collections.defaultdict(collections.Counter) if out is None else out
    if isinstance(value, bool):
        return out
    if isinstance(value, (int, float)):
        out[path][round(float(value), 2)] += 1
    elif isinstance(value, dict):
        for key, inner in value.items():
            if key not in SKIP:
                numbers(inner, f"{path}.{key}", out)
    elif isinstance(value, list):
        for inner in value:
            numbers(inner, path + "[]", out)
    return out


def compare(base, base_again, now):
    """Reports whose numbers differ from the base; a place that already differs between two base reads (a clock, a counter) is left out and listed."""
    moved, restless, counted = {}, {}, 0
    for key, (status, body) in base.items():
        label = key[0] + ("" if key[1] == "{}" else " ?site=S1")
        new_status, new_body = now[key]
        if new_status != 200 or new_body is None:
            moved[label] = f"answered {new_status}"
            continue
        a, again, b = numbers(body), numbers(base_again[key][1]), numbers(new_body)
        shaky = {p for p in set(a) | set(again) if a.get(p) != again.get(p)}
        if shaky:
            restless[label] = sorted(shaky)[:5]
        diff = [p for p in set(a) | set(b) if p not in shaky and a.get(p) != b.get(p)]
        counted += sum(sum(c.values()) for p, c in a.items() if p not in shaky)
        if diff:
            empty = collections.Counter()
            gone_new = [(p, sorted(((a.get(p) or empty) - (b.get(p) or empty)).elements()), sorted(((b.get(p) or empty) - (a.get(p) or empty)).elements())) for p in sorted(diff)]
            moved[label] = {"where": [(p, gone[:8], new[:8]) for p, gone, new in gone_new[:8]], "all": gone_new, "base": body, "now": new_body}
    return moved, restless, counted


LOGS = ("/api/reports/operations/audit-trail", "/api/reports/operations/user-activity")   # who changed what: one line more for every status change


def by_design(label, found, changes):
    """True when a difference is exactly what a status change is meant to show; nothing about money."""
    path = label.split(" ?")[0]
    if path in LOGS:
        return all(round(sum(new) - sum(gone), 2) == changes for _, gone, new in found["all"])
    if path == "/api/dashboard/company-insights/insights_v1":      # the two site counts
        kpis = lambda body: {k["kpi_key"]: k.get("value") for sec in body["sections"] for k in sec["kpis"]}  # noqa: E731
        a, b = kpis(found["base"]), kpis(found["now"])
        return ({k for k in set(a) | set(b) if a.get(k) != b.get(k)} == {"active_sites", "inactive_sites"}
                and b["active_sites"] == a["active_sites"] - 1 and b["inactive_sites"] == a["inactive_sites"] + 1)
    if path == "/api/labour-register/haazri/today":                # today's haazri list offers only sites that can take an entry
        rows = lambda body: {r["site_id"]: json.dumps(r, sort_keys=True) for r in body["sites"]}  # noqa: E731
        a, b = rows(found["base"]), rows(found["now"])
        mine = next(r for r in found["base"]["sites"] if r["site_id"] == SITE)
        return b == {k: v for k, v in a.items() if k != SITE} and mine["entries"] == 0 and not mine["contractors"]
    return False


def judge(name, moved, counted, changes):
    meant = {label: found["where"] for label, found in moved.items() if isinstance(found, dict) and by_design(label, found, changes)}
    wrong = {label: (found["where"] if isinstance(found, dict) else found) for label, found in moved.items() if label not in meant}
    log["seen"][name] = {"by_design": meant, "not_explained": wrong}
    note(f"{name}: every number of every report is the same as at the start", not wrong,
         {"numbers compared": counted, "not explained": wrong, "by design (site counts, today's haazri list, the log of changes)": sorted(meant)})


def status_of():
    return next(s for s in owner.get(f"{BASE_URL}/api/site-inactive/overview", timeout=110).json()["sites"] if s["id"] == SITE)


def change(direction):
    r = owner.post(f"{BASE_URL}/api/site-inactive/{SITE}/{direction}", json={"reason": f"TEST pocket 11 heavy site {TAG}", "confirm_name": NAME}, timeout=600)
    body = r.json()
    event = body.get("event") or {}
    proof = event.get("proof") or {}
    note(f"{direction}: the app's own proof says Before = After", r.status_code == 200 and proof.get("equal") is True and proof.get("difference_count") == 0,
         {"http": r.status_code, "kind": event.get("kind"), "numbers_checked": proof.get("numbers_checked"), "attempts": proof.get("attempts"),
          "reports": len(proof.get("reports") or []), "entry_kinds": len(proof.get("entries") or []), "detail": body.get("detail")})
    return event


start = status_of()
note("start: S1 Site is active", start["status"] == "active", {k: start[k] for k in ("status", "entries", "unchecked", "last_entry_date")})
assert start["status"] == "active"

paths = [p for p in all_get_routes() if not p.startswith(NOT_REPORTS) and not NOT_REPORT_WORDS.search(p) and p != "/api/"]
specs = [(p, {}) for p in paths] + [(p, {"site_id": SITE, "site_ids": SITE}) for p in paths]
first = snapshot(specs)
kept = [(key[0], json.loads(key[1])) for key, (status, body) in first.items() if status == 200 and body is not None]
log["seen"]["get_routes_tried"] = len(paths)
log["seen"]["not_answering_without_more_input"] = sorted({f"{key[0]} -> {status}" for key, (status, body) in first.items() if key[1] == "{}" and (status != 200 or body is None)})
base = {key: value for key, value in first.items() if value[0] == 200 and value[1] is not None}
base_again = snapshot(kept)
log["seen"]["reports_read"] = sorted({key[0] for key in base})
note("before: every report that answers was read twice", len(base) > 300 and all(base_again[k][0] == 200 for k in base),
     {"routes tried": len(paths), "reports answering": len({k[0] for k in base}), "reads (with and without the site filter)": len(base)})

event = change("deactivate")
during = snapshot(kept)
moved, restless, counted = compare(base, base_again, during)
log["seen"]["restless_places"] = restless
note("before: no number moved by itself between the two readings (so nothing is left out of the comparison)", not restless, restless)
judge("while inactive", moved, counted, 1)

# the site is view only now: three refusals that must write nothing, and reading / checking stay open
said = "site inactive hai — sirf dekhne ke liye"
items = owner.get(f"{BASE_URL}/api/items", params={"search": "TEST P10 Cement", "limit": 20}, timeout=110).json()
item = next(i for i in (items if isinstance(items, list) else items.get("items") or items.get("data") or []) if i["name"] == "TEST P10 Cement")
r = owner.post(f"{BASE_URL}/api/challans", timeout=110, json={
    "challan_date": TODAY, "site_id": SITE, "party_id": "7fd2ea6c-5663-41f6-bca9-df93fdd64c14", "party_type": "supplier", "company_challan_no": f"P11-{TAG}", "vehicle_no": "UP32 TS 1111",
    "remarks": f"TEST P11 must be refused {TAG}", "grand_total": 100, "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": "bag", "quantity": 1, "rate": 100, "amount": 100}]})
note("inactive: a new challan on the site is refused", r.status_code == 409 and said in r.text, f"{r.status_code} {r.text[:200]}")
bank = owner.get(f"{BASE_URL}/api/bank-accounts", params={"limit": 200}, timeout=110).json()["accounts"][0]["id"]
r = owner.post(f"{BASE_URL}/api/supplier-settlements/bills/e08191e3-328f-4a08-8954-a12135464ff8/withholding-remittances", timeout=110,
               json={"effective_date": TODAY, "amount": 1, "reason": "TEST p11 must be refused", "bank_account_id": bank, "reference": f"P11-{TAG}"})
note("inactive: a TDS deposit on a bill of the site is refused", r.status_code == 409 and said in r.text, f"{r.status_code} {r.text[:200]}")
r = owner.post(f"{BASE_URL}/api/payments", timeout=110, json={"site_id": SITE, "party_id": "7fd2ea6c-5663-41f6-bca9-df93fdd64c14", "party_type": "supplier", "amount": 1,
               "payment_type": "supplier", "payment_date": TODAY, "remarks": "TEST p11 must be refused", "is_cash": False, "bank_account_id": bank})
note("inactive: a payment on the site is refused", r.status_code == 409 and said in r.text, f"{r.status_code} {r.text[:200]}")
r = owner.get(f"{BASE_URL}/api/bills/e08191e3-328f-4a08-8954-a12135464ff8", timeout=110)
note("inactive: an old bill of the site still opens", r.status_code == 200 and r.json()["bill"]["grand_total"] == 10000, r.status_code)
row = status_of()
note("inactive: Inactive Sites screen shows the site inactive with its proof", row["status"] == "inactive" and row["proof_event_id"] == event.get("id") and row["entries_after_inactive"] == 0,
     {k: row[k] for k in ("status", "entries", "entries_after_inactive", "proof_event_id")})

change("reactivate")
after = snapshot(kept)
moved, _, counted = compare(base, base_again, after)
judge("active again", moved, counted, 2)
end = status_of()
note("end: S1 Site is active again and holds the same entries", end["status"] == "active" and end["entries"] == start["entries"] and end["unchecked"] == start["unchecked"],
     {k: end[k] for k in ("status", "entries", "unchecked", "last_entry_date")})
print("DONE fails:", log["fails"], "| journal", OUT, flush=True)
