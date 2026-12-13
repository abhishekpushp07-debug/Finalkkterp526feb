"""Phase 2 pocket: CA Master Book keeps its 'Bank Book check' line when P2 bank / UPI money came in (read-only)."""
import asyncio
import sys

sys.path.insert(0, "/app/backend")
import probe

db = probe.db
BAD = []


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


async def desk(code, start, end):
    from ca_book.reports import Desk
    cid = db.companies.find_one({"code": code})["id"]
    user = db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})
    return await Desk(user, start, end).load()


async def main():
    from ca_book.reports import BANK, PAID, bank_facts
    d = await desk("ST7301", "2026-04-01", "2026-12-31")
    banked = lambda keys: round(sum(r["amount"] for k in keys for r in d.rows[k] if r["mode"] == BANK), 2)  # noqa: E731
    ok(d.check["matches"], "Bank Book and Audit bank totals match")
    ok(d.p2_bank > 0, f"ST7301 has P2 bank / UPI money received: {d.p2_bank}")
    ok(abs(banked(("govt", "received")) + d.p2_bank - d.check["received"]) < 0.01, "received in bank = book heads + P2 bank money")
    ok(abs(banked(PAID) - d.check["paid"]) < 0.01, "paid from bank = book heads")
    ok(d.bank_tie, "bank tie holds")
    facts = dict(bank_facts(d))
    ok("Bank Book check" in facts and "P2 money received in bank" in facts and "88,950" in facts["P2 money received in bank"],
       "both lines shown, P2 amount named")
    ok(all(r["kind"] != "P2 money received" for r in d.rows.get("p2", [])), "P2 money received still not in the book's heads")
    w = await desk("WA2606", "2026-04-01", "2026-12-31")
    wf = dict(bank_facts(w))
    print("WA2606", w.check["matches"], w.p2_bank, w.bank_tie, list(wf))
    ok((not w.p2_bank) <= ("P2 money received in bank" not in wf), "no P2 bank money -> no P2 line")
    print("BAD", len(BAD), BAD)


asyncio.run(main())
sys.exit(1 if BAD else 0)
