"""Phase 2.7b (owner 2026-12-07 §7): the Current Status card's 'baaki' lines — sirf jaankari, jod mein nahi. Supplier ka baaki /
advance, Salary baaki, Lender ka mool baaki aur byaaj baaki, baaki individuals ka baaki type-wise. Every figure is the party's own
ledger from the beginning to today (party_dues_card, the Total Party Dues / Dues & Advance Book engine), so the numbers match there.
Dues and advance stay apart; one party's advance never lowers another's due."""
from collections import defaultdict

import party_dues_card
from ledger_periods import validate_period
from supplier_settlement import money

OWN = ("supplier", "staff", "lender")


def person(name, line):
    return {"name": name, "status": line["status"], **{k: line[k] for k in ("principal_due", "interest_due") if k in line}}


def apart(people):
    dues = [p for p in people if p["status"] < 0]
    advance = [p for p in people if p["status"] > 0]
    out = {"dues": money(sum(-p["status"] for p in dues)), "advance": money(sum(p["status"] for p in advance)),
           "dues_count": len(dues), "advance_count": len(advance),
           "people": sorted([{**p, "baaki": money(abs(p["status"]))} for p in dues + advance], key=lambda p: -p["baaki"])}
    if any("principal_due" in p for p in people):
        out["principal_due"] = money(sum(p.get("principal_due", 0) for p in dues))
        out["interest_due"] = money(sum(p.get("interest_due", 0) for p in dues))
    return out


def card(types, site_id=None):
    """One card's lines: the company (each individual's whole position) or one site (his position on that site)."""
    groups = {}
    for t in types:
        people = [person(i["party_name"], r) for i in t["individuals"] for r in ([i["subtotal"]] if site_id is None else
                  [r for r in i["rows"] if r["site_id"] == site_id])]
        groups[t["party_type"]] = (t["label"], apart(people))
    others = [{"party_type": code, "label": label, **lines} for code, (label, lines) in groups.items() if code not in OWN and (lines["dues"] or lines["advance"])]
    empty = apart([])
    salary, lender = groups.get("staff", ("Staff", empty)), groups.get("lender", ("Lender", empty))
    return {"supplier": groups.get("supplier", ("Supplier", empty))[1], "salary": salary[1], "lender": lender[1],
            "others": {"dues": money(sum(o["dues"] for o in others)), "advance": money(sum(o["advance"] for o in others)),
                       "types": sorted(others, key=lambda o: -o["dues"])},
            "due": due_of(salary, lender, others)}


def due_of(salary, lender, others):
    """Phase 3 (owner 2026-12-07 §9), Cumulative ka due: har non-supplier individual ka sirf 'dena hai' (payment se zyada), type-wise.
    Staff = salary baaki, Lender = sirf byaaj baaki (mool sirf jaankari), baaki types = bill - payment. Supplier nahi (bill me pehle se)."""
    lines = [{"party_type": "staff", "label": salary[0], "due": salary[1]["dues"]},
             {"party_type": "lender", "label": f"{lender[0]} (sirf byaaj)", "due": lender[1].get("interest_due", 0.0)},
             *({"party_type": o["party_type"], "label": o["label"], "due": o["dues"]} for o in others)]
    return {"total": money(sum(x["due"] for x in lines)), "types": sorted([x for x in lines if x["due"]], key=lambda x: -x["due"]),
            "principal_info": lender[1].get("principal_due", 0.0)}


async def view(user, sites=None, as_of=None):
    validate_period(None, as_of)
    data = await party_dues_card.view(user, sites or None, end=as_of or None)
    site_ids = {r["site_id"] for t in data["types"] for i in t["individuals"] for r in i["rows"] if r["site_id"]}
    by_site = defaultdict(dict)
    for sid in site_ids:
        by_site[sid] = card(data["types"], sid)
    return {"as_of": data["as_of"], "company": card(data["types"]), "sites": by_site, "unread": data["unread"],
            "note": "Sirf jaankari: kisi total, Status ya profit me nahi judta. Har party ka apna ledger, shuru se is tareekh tak."}
