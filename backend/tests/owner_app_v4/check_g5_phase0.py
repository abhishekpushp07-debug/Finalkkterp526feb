"""Guide 5.0.1 / App Phase 0 complete (reads only): every report of the 19 website screens that were missing opens through the pipeline with
the website's own figures (Report check), refuses a missing required filter like the website, follows the website's rights (a person without
the right gets 403 and no catalog line), and a site-limited person sees exactly what the website shows him. Home stays the Owner's 35 lines.
Run: cd /app/backend/tests/owner_app_v4 && python check_g5_phase0.py"""
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests/owner_app_v4")
import probe  # noqa: E402

from owner_app import home, r_family, r_more, registry  # noqa: E402

DOOR = "/api/owner-app/v1"
BAD = []
NEW = [s["id"] for s in r_family.REPORTS] + [s["id"] for s in r_more.REPORTS]
REQUIRED = {s["id"] for s in registry.REPORTS.values() if s["id"] in NEW and any(f.get("required") for f in s["filters"])}
SERVER_NEEDS = {"quick.people.transactions"}   # the website's own server asks for a party type / parties first


def ok(cond, label, *info):
    print("PASS" if cond else "FAIL", label, *([str(x)[:300] for x in info] if not cond else []))
    if not cond:
        BAD.append(label)


cid = probe.db.companies.find_one({"code": "ST7301"})["id"]
person = {u["name"]: u for u in probe.db.users.find({"company_id": cid, "name": {"$in": ["Step Checker", "S1 Site Supervisor"]}},
                                                     {"_id": 0, "id": 1, "name": 1, "permission_keys": 1, "assigned_site_ids": 1})}

# 1. Owner: every new report opens with the website's figures, or refuses only where the website also asks first
opened, checked, empty, refused, broken = 0, 0, 0, [], []
for rid in NEW:
    r = probe.get("ST7301", f"{DOOR}/reports/{rid}")
    if r.status_code == 400 and (rid in REQUIRED or rid in SERVER_NEEDS):
        refused.append(rid)
        continue
    if r.status_code != 200:
        broken.append((rid, r.status_code, r.text[:120]))
        continue
    opened += 1
    c = probe.get("ST7301", f"{DOOR}/check/{rid}").json()
    if c.get("ok"):
        checked += 1
    elif c.get("nothing_to_compare"):
        empty += 1
    else:
        broken.append((rid, "check", [x for x in c.get("checks", []) if not x.get("ok")][:2]))
ok(not broken, f"Owner: {len(NEW)} new reports open, Report check OK {checked}, no test data {empty}", broken[:4])
ok(set(refused) == (REQUIRED | SERVER_NEEDS) - {x[0] for x in broken}, "a missing required filter is refused (400) like the website", sorted(refused))
ok(len(NEW) == sum(len(v) for v in r_family.CATALOGS.values()) + len(r_more.REPORTS) == 167, "the 19 screens bring every one of their reports (148 + 19)", len(NEW))

# 2. with the required filter the same reports open and match the website
picks = {"full.parties.ledger.party": "party", "full.parties.transaction-summary": "party"}
party = probe.get("ST7301", f"{DOOR}/lists/parties?limit=5").json()["items"][0]["id"]
site = probe.get("ST7301", f"{DOOR}/lists/sites?limit=5").json()["items"][0]["id"]
wallet = probe.get("ST7301", f"{DOOR}/lists/cash-wallets?limit=5").json()["items"][0]["id"]
staff = probe.get("ST7301", "/api/salary-v2/dropdown/staff").json()["staff"][0]["id"]
kinds = probe.get("ST7301", f"{DOOR}/lists/party-types").json()["items"][0]["id"]
query = {"full.parties.ledger.party": f"party={party}", "full.parties.transaction-summary": f"party={party}", "wallet-ledger": f"wallet={wallet}",
         "staff-ledger": f"staff={staff}", "quick.people.transactions": f"party_types={kinds}",
         **{rid: f"sites={site}" for rid in REQUIRED if rid.startswith("wp.")}}
for rid in sorted(REQUIRED | SERVER_NEEDS):
    q = query.get(rid)
    r = probe.get("ST7301", f"{DOOR}/reports/{rid}?{q}")
    c = probe.get("ST7301", f"{DOOR}/check/{rid}?{q}").json() if r.status_code == 200 else {}
    ok(r.status_code == 200 and (c.get("ok") or c.get("nothing_to_compare")), f"{rid} with {q.split('=')[0]}: opens, Report check", r.status_code, r.text[:160])

# 3. rights: the pipeline says yes / no exactly where the website's own address says yes / no for the same person
checker = person["Step Checker"]
wrong, sample = [], [x for x in NEW if x not in REQUIRED and x not in SERVER_NEEDS][::5] + ["owner-alerts", "outstanding.payables", "register.loans", "expense.summary"]
catalog = probe.get("ST7301", f"{DOOR}/catalog", who=checker["id"]).json()
listed = {r["id"] for g in catalog.get("more", []) for r in g.get("reports", [])}
for rid in sample:
    spec = registry.REPORTS[rid]
    source = spec["source"][0].split("?")[0]
    if "{" in source:
        continue
    web = probe.get("ST7301", source + ("?view=report" if "detailed-analysis" in source else ""), who=checker["id"]).status_code
    app = probe.get("ST7301", f"{DOOR}/reports/{rid}", who=checker["id"]).status_code
    if (web == 403) != (app == 403) or (app == 403) == (rid in listed):
        wrong.append((rid, "website", web, "pipeline", app, "listed", rid in listed))
ok(not wrong, f"Step Checker: pipeline yes / no = website yes / no ({len(sample)} reports), catalog lists only what opens", wrong[:5])

# 4. a site-limited person: the pipeline shows exactly the website's answer for him (Report check as him)
sup = person["S1 Site Supervisor"]
seen = []
for rid in ["outstanding.payables", "outstanding.receivables", "category-kharch", "inventory.summary", "expense.summary", "register.roznamcha", "transfer.summary"]:
    if rid not in registry.REPORTS:
        continue
    r = probe.get("ST7301", f"{DOOR}/reports/{rid}", who=sup["id"])
    if r.status_code == 403:
        seen.append((rid, 403))
        continue
    c = probe.get("ST7301", f"{DOOR}/check/{rid}", who=sup["id"]).json()
    seen.append((rid, r.status_code, c.get("ok") or c.get("nothing_to_compare")))
ok(all(x[1] == 403 or (x[1] == 200 and x[2]) for x in seen), "S1 Site Supervisor: pipeline = website for him, or 403 like the website", seen)
owner_pay = probe.get("ST7301", f"{DOOR}/reports/outstanding.payables").json()
sup_pay = probe.get("ST7301", f"{DOOR}/reports/outstanding.payables", who=sup["id"])
if sup_pay.status_code == 200:
    total = lambda a: next(t["value"] for b in a["blocks"] if b and b.get("type") == "tiles" for t in b["items"] if t["label"] == "Total pending")  # noqa: E731
    ok(total(sup_pay.json()) <= total(owner_pay), "site-limited Payables never more than the company's", total(sup_pay.json()), total(owner_pay))

# 5. Home is still the Owner's 35 lines in 4 groups; the new reports live in 'Aur reports'
lines = [x for _, _, rows in home.HOME for x in rows]
ok(len(lines) == 35 and len(home.HOME) == 4, "Home: 35 lines, 4 groups", len(lines))
ok(not (set(NEW) & home.ON_HOME), "no new report was put on Home")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
