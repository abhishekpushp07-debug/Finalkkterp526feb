"""Phase 2 A1 (read only, ST7301 / WA2606): Report check compares type, Checking, bank (payments) and the salary slip month too; a register
with nothing to compare is never OK; long lists are compared on their last page too; deeper levels come from across the list."""
import sys
import probe
from owner_app import check, r_registers2 as r2, regkit as rk

BAD = []


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


for kind in ("bills", "payments", "challans", "salary-payments"):
    cards = probe.get("ST7301", f"/api/detailed-reports/{kind}?date_from=2026-04-01&date_to=2026-12-31&page=1&limit=50").json()["cards"]
    table = {"rows": [rk.card_line(kind, c) for c in cards]}
    ok(rk.core_check(kind, table, cards, rk.core_pairs(kind))["ok"], f"{kind}: true rows pass")
    bends = [("type", "Something else"), ("checking", "Checked" if table["rows"][0]["checking"] != "Checked" else "Unchecked")]
    bends += [("bank", "Another bank - 0000")] if kind == "payments" else []
    bends += [("type", "Payout · 2001-01")] if kind == "salary-payments" else []
    for key, wrong in bends:
        bent = {"rows": [dict(table["rows"][0], **{key: wrong}), *table["rows"][1:]]}
        ok(not rk.core_check(kind, bent, cards, rk.core_pairs(kind))["ok"], f"{kind}: a wrong {key} ({wrong}) is caught")

rows = probe.get("ST7301", f"{r2.BOOK['register.labour'][0]}?date_from=2026-04-01&date_to=2026-12-31").json()["entries"]
lines = [r2.book_line("register.labour", r) for r in rows[:30]]
pairs = [("party", lambda r: r.get("party_name")), ("site", lambda r: r.get("site_name")), ("state", r2.apart_state)]
ok(rk.core_check("labour", {"rows": lines}, rows, pairs)["ok"], "labour: true rows pass party / site / Haal")
for key, wrong in (("party", "Someone else"), ("site", "Other site"), ("state", "Bill bana · Checked")):
    bent = {"rows": [dict(lines[0], **{key: wrong}), *lines[1:]]}
    ok(not rk.core_check("labour", bent, rows, pairs)["ok"], f"labour: a wrong {key} is caught")

for code, rid in (("WA2606", "register.labour"), ("ST7301", "register.labour"), ("ST7301", "register.payments")):
    d = probe.get(code, f"/api/owner-app/v1/check/{rid}").json()
    d = d.get("result", d)
    names = [c["name"] for c in d["checks"]]
    zero = all(not check.something(c["left"]) and not check.something(c["right"]) for c in d["checks"] if not c.get("opens_only"))
    print(code, rid, "ok", d["ok"], "nothing", d["nothing_to_compare"], "checks", len(names))
    ok(d["nothing_to_compare"] == zero and (not zero or not d["ok"]), f"{code} {rid}: all-zero = 'nothing to compare', never OK")
    if rid == "register.payments":
        ok(any("last page" in n for n in names), f"{code} {rid}: the last page is compared too")

links = [{"_open": {"report": r, "params": {"n": i}}} for r in list(check.registry.REPORTS)[:2] for i in range(9)]
picked = check.first_levels({"blocks": [{"rows": links}]})
ok([x["params"]["n"] for x in picked] == [0, 0, 4, 4, 8, 8], "deeper rows from across each list (first, middle, last)")
whole = probe.get("ST7301", "/api/owner-app/v1/check").json()
whole = whole.get("result", whole)
off = [r["report"]["id"] for r in whole["reports"] if not r["ok"] and not r.get("nothing_to_compare")]
print("whole check", len(whole["reports"]), "nothing", whole.get("nothing_to_compare"), "not ok", off)
ok(whole["ok"] and not off, "ST7301: every report OK or 'nothing to compare'")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
