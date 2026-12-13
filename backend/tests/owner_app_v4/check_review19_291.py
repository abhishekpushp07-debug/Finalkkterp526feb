"""Review 19 R-BUG-291 + 318 (read only): the apart-read row check catches a wrong number, date, party or site (not only money); a level
that only opened is marked and never counts as a comparison; each different deeper report is opened (up to 3)."""
import sys
import asyncio

import probe
from owner_app import check, regkit as rk

BAD = []


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


for kind in ("bills", "payments", "challans", "salary-payments"):
    cards = probe.get("ST7301", f"/api/detailed-reports/{kind}?page=1&limit=5").json()["cards"]
    table = {"rows": [rk.card_line(kind, c) for c in cards]}
    ok(rk.core_check(kind, table, cards, rk.core_pairs(kind))["ok"], f"{kind}: true rows pass")
    for key, wrong in (("ref", "X/1"), ("date", "2001-01-01"), ("party", "Someone else"), ("amount", 123456.78)):
        bent = {"rows": [dict(table["rows"][0], **{key: wrong}), *table["rows"][1:]]}
        ok(not rk.core_check(kind, bent, cards, rk.core_pairs(kind))["ok"], f"{kind}: a wrong {key} is caught")
    if cards[0].get("site_name"):
        bent = {"rows": [dict(table["rows"][0], site="Other site"), *table["rows"][1:]]}
        ok(not rk.core_check(kind, bent, cards, rk.core_pairs(kind))["ok"], f"{kind}: a wrong site is caught")

reports = list(check.registry.REPORTS)[:4]
section = {"blocks": [{"rows": [{"_open": {"report": r, "params": {}}} for r in reports for _ in range(2)]}]}
ok([x["report"] for x in check.first_levels(section)] == reports[:check.DEEPER] * 2, "each different deeper report (up to 3), its rows from across the list (12 Dec: first + last here)")


async def fake_run(report, params):
    return {"blocks": [{"type": "tiles"}]}


async def opened():
    real = dict(check.registry.CHECKS)
    rid = reports[0]
    check.registry.CHECKS.pop(rid, None)   # a deeper report without its own check: it only opens
    try:
        return await check.level(fake_run, None, {"report": rid, "params": {}})
    finally:
        check.registry.CHECKS.clear()
        check.registry.CHECKS.update(real)


got = asyncio.run(opened())
print("deeper level without its own check:", got)
ok(len(got) == 1 and got[0]["opens_only"] and got[0]["ok"], "an only-opened level is marked opens_only")
ok(not (any(not c.get("opens_only") for c in got) and all(c["ok"] for c in got)), "so a report with only that is never OK (the gate in check.one)")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
