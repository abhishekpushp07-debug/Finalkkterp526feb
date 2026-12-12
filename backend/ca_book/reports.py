"""The eleven reports of the CA Master Book, drawn as Universal Book blocks so the screen, the PDF and the Excel show the same figures.
Only In Audit rows are read (audit_book.Book), except Tax Credit, which shows the Tax Office's own figures; what the Owner left out never reaches the other reports."""
import asyncio
import hashlib
from datetime import datetime
from zoneinfo import ZoneInfo

import salary_tds
from audit_book import BANK, CASH, COLUMNS, KEYS, SECTIONS, WALLET, Book, need
from deps import db
from supplier_settlement import external_bill_query, money
from universal_book import blocks as b
from universal_book.filters import day_text, period_text

from . import tax
from rejected_rule import counting
from tax_office import office_id

IST = ZoneInfo("Asia/Kolkata")
USED = [k for k in KEYS if k != "pc"]
PAID = ("supplier", "subcontractor", "labour", "salary", "expenses", "loan", "bg", "p2", "other_out")
P2_MODE = "Account"   # audit_book: the P2 amount goes to the supplier from the P2 account
TITLES = {s[0]: s[1] for s in SECTIONS}
R = "rupee"   # money to the paisa
BILL_FIELDS = {"_id": 0, "id": 1, "bill_no": 1, "party_id": 1, "site_id": 1, "bill_date": 1, "supplier_invoice_no": 1, "subtotal": 1, "discount_amount": 1,
               "transport_charge": 1, "labour_charge": 1, "other_charge": 1, "gst_percent": 1, "transport_gst_percent": 1, "labour_gst_percent": 1,
               "other_gst_percent": 1, "gst_amount": 1, "tax_amount": 1, "total_amount": 1, "grand_total": 1, "withholding_amount": 1, "is_audit": 1}
SEGMENTS = {"summary": "Overview", "gst_register": "Purchases", "gst_balance": "Balance with Govt authority", "tds_balance": "Balance with Govt authority",
            "tax_credit": "Balance with Govt authority", "gst_return": "Balance with Govt authority",
            "party_payments": "Payments", "expenses": "Payments", "salary": "Payments", "govt": "Receipts", "bank": "Bank and finance", "loans": "Bank and finance"}


def total(rows, field="amount"):
    return money(sum(r.get(field) or 0 for r in rows))


def grouped(rows, key, fields=("amount",)):
    """{group: {entries, field totals}} in first-seen order."""
    out = {}
    for r in rows:
        g = out.setdefault(key(r), {"entries": 0, **{f: 0.0 for f in fields}})
        g["entries"] += 1
        for f in fields:
            g[f] += r.get(f) or 0
    return {k: {f: (v if f == "entries" else money(v)) for f, v in g.items()} for k, g in out.items()}


def sums(rows, fields):
    return {f: (sum(r.get(f) or 0 for r in rows) if f == "entries" else total(rows, f)) for f in fields}


def month(r):
    return r["date"][:7]


def quarter(day):
    y, m = int(day[:4]), int(day[5:7])
    fy = y if m >= 4 else y - 1
    q = (m - 4) % 12 // 3
    return f"{fy}-{str(fy + 1)[2:]} Q{q + 1} ({('Apr-Jun', 'Jul-Sep', 'Oct-Dec', 'Jan-Mar')[q]})"


def by_mode(rows):
    out = {BANK: 0.0, CASH: 0.0, WALLET: 0.0, P2_MODE: 0.0, "other": 0.0}
    for r in rows:
        out[r["mode"] if r["mode"] in out else "other"] += r["amount"]
    return {k: money(v) for k, v in out.items()}


def mode_cols(rows):
    more = [b.col(key, label, R) for key, label in (("p2", "P2 account"), ("other", "No bank on entry")) if any(r.get(key) for r in rows)]
    return [b.col("bank", "Bank", R), b.col("cash", "Cash", R), b.col("wallet", "Wallet", R), *more, b.col("amount", "Total", R)]


def mode_row(rows):
    m = by_mode(rows)
    return {"entries": len(rows), "bank": m[BANK], "cash": m[CASH], "wallet": m[WALLET], "p2": m[P2_MODE], "other": m["other"], "amount": total(rows)}


MODE_KEYS = ["entries", "bank", "cash", "wallet", "p2", "other", "amount"]


class Desk:
    """Everything the reports read, fetched once."""

    def __init__(self, user, start, end, site_ids=None):
        need(user, "view")
        self.user, self.book = user, Book(user, start, end, site_ids)
        self.cid, self.start, self.end = self.book.cid, start, end

    async def load(self):
        book = self.book
        data, self.check, self.own, firm, sites = await asyncio.gather(
            book.rows(USED), book.bank_check(), tax.settings(self.cid), db.companies.find_one({"id": self.cid}, {"_id": 0, "name": 1}),
            db.sites.find({"company_id": self.cid}, {"_id": 0, "id": 1, "name": 1}).to_list(None))
        self.firm, self.site_names = (firm or {}).get("name") or "", {s["id"]: s.get("name") or "" for s in sites}
        self.rows = {key: [r for r in rows if r["audit"]] for key, rows in data.items()}
        flat = [r for rows in self.rows.values() for r in rows]
        for r in flat:
            r["pid"], r["sid"] = r.get("party_id"), r.get("site_id")
        await book.named(flat)
        for rows in self.rows.values():
            rows.sort(key=lambda r: (r["date"], r["ref"], r["id"] or ""))
        self.parties, self.bills, _, self.ra_gst = await asyncio.gather(self.load_parties({r["pid"] for r in flat if r["pid"]}),
                                                                        self.load_bills([r["id"] for r in self.rows["bills"]]), self.load_tds(),
                                                                        self.load_ra_gst({r.get("source_id") for r in self.rows["govt"]} - {None}))
        self.own_state = (tax.state_of(self.own["gstin"]) or (None, None))[0]
        self.register = [self.invoice(r) for r in self.rows["bills"]]
        banked = lambda keys: money(sum(r["amount"] for key in keys for r in self.rows[key] if r["mode"] == BANK))  # noqa: E731
        # Owner rule (plan 12 Dec, Phase 2): P2 money received in a bank account (bank / UPI) is not in Audit, but it is in the Bank Book:
        # the check counts it apart and says so, instead of losing the Bank Book check line.
        self.p2_bank = money(sum(r["amount"] for r in data.get("p2") or [] if r.get("kind") == "P2 money received" and r.get("bank_id")))
        # True only when every bank entry of the period is in this book (or is that P2 money) and the totals are the Bank Book's own.
        self.bank_tie = bool(self.check["matches"]) and abs(banked(PAID) - self.check["paid"]) < 0.01 \
            and abs(banked(("govt", "received")) + self.p2_bank - self.check["received"]) < 0.01
        return self

    async def load_parties(self, ids):
        if not ids:
            return {}
        return {p["id"]: p async for p in db.parties.find({"company_id": self.cid, "id": {"$in": list(ids)}},
                                                          {"_id": 0, "id": 1, "name": 1, "gstin": 1, "pan": 1, "party_type": 1})}

    async def load_ra_gst(self, ids):
        """1M.3 the RA bill GST box of each receipt (a cancel line reads its original's)."""
        return {x["id"]: x async for x in db.govt_receipts.find({"company_id": self.cid, "id": {"$in": list(ids)}}, {"_id": 0, "id": 1, "ra_bill_gst": 1, "receipt_date": 1})} if ids else {}

    async def load_bills(self, ids):
        if not ids:
            return {}
        return {x["id"]: x async for x in db.bills.find({"company_id": self.cid, "id": {"$in": ids}}, BILL_FIELDS)}

    async def load_tds(self):
        """TDS the company cut on party bills (In Audit bills only) and what it deposited, with the amount still to deposit before the period."""
        every = await db.bills.find({"company_id": self.cid, "is_deleted": {"$ne": True}, "withholding_amount": {"$gt": 0}, "bill_date": {"$lte": self.end},
                                     **self.book.scope, **external_bill_query()}, BILL_FIELDS).to_list(20000)
        held = {x["id"]: x for x in every if tax.totals(x)[1] > 0 or x.get("is_audit") is True}
        # TDS bills that are not In Audit stay off this sheet; their bank deposits are still bank entries, so the sheet says so instead of staying silent.
        out = [x for x in every if x["id"] not in held]
        out_paid = await db.bill_withholding_remittances.find(
            counting({"company_id": self.cid, "is_deleted": {"$ne": True}, "remittance_date": {"$gte": self.start, "$lte": self.end}, "bill_id": {"$in": [x["id"] for x in out]}}),
            {"_id": 0, "amount": 1}).to_list(20000) if out else []
        self.tds_left = {"bills": len(out), "tds": money(sum(x["withholding_amount"] for x in out)), "deposits": len(out_paid),
                         "paid": money(sum(x.get("amount") or 0 for x in out_paid))}
        paid = await db.bill_withholding_remittances.find(
            counting({"company_id": self.cid, "is_deleted": {"$ne": True}, "remittance_date": {"$lte": self.end}, "bill_id": {"$in": list(held)}}),
            {"_id": 0, "id": 1, "bill_id": 1, "bill_no": 1, "remittance_date": 1, "reference": 1, "amount": 1, "bank_account_id": 1}).to_list(20000) if held else []
        pays = await db.payments.find(counting({"company_id": self.cid, "is_deleted": {"$ne": True}, "payment_kind": {"$in": ["payment_tds", "tds_only"]},
                                       "payment_date": {"$lte": self.end}, **self.book.scope}),
                                      {"_id": 0, "party_id": 1, "payment_no": 1, "payment_date": 1, "tds_amount": 1, "tds_challan_no": 1, "bank_account_id": 1}).to_list(20000)
        names = await self.load_parties({x["party_id"] for x in held.values()} | {x["party_id"] for x in pays})
        accounts = (await self.book.bank())["accounts"]
        self.tds_held = [{"party_id": x["party_id"], "party": (names.get(x["party_id"]) or {}).get("name") or "", "pan": (names.get(x["party_id"]) or {}).get("pan") or "",
                          "date": x["bill_date"], "bill": tax.totals(x)[0], "tds": money(x["withholding_amount"])} for x in held.values()]
        self.tds_paid = []
        for x in paid:
            bill, account = held[x["bill_id"]], accounts.get(x.get("bank_account_id")) or {}
            self.tds_paid.append({"party_id": bill["party_id"], "party": (names.get(bill["party_id"]) or {}).get("name") or "", "date": x["remittance_date"],
                                  "ref": x.get("reference") or "", "bill_no": x.get("bill_no") or bill.get("bill_no") or "", "amount": money(x.get("amount") or 0),
                                  "bank": " ".join(t for t in (account.get("bank_name"), (account.get("account_no") or "")[-4:]) if t)})
        # TDS cut on a payment (Payment + TDS / Only TDS) is deposited the same day: it is both "cut" and "deposited", never left to deposit
        for x in pays:
            party, account = names.get(x["party_id"]) or {}, accounts.get(x.get("bank_account_id")) or {}
            tds = money(x.get("tds_amount") or 0)
            self.tds_held.append({"party_id": x["party_id"], "party": party.get("name") or "", "pan": party.get("pan") or "", "date": x["payment_date"],
                                  "bill": 0.0, "tds": tds, "payment": True})
            self.tds_paid.append({"party_id": x["party_id"], "party": party.get("name") or "", "date": x["payment_date"], "ref": x.get("tds_challan_no") or "",
                                  "bill_no": f"{x.get('payment_no') or ''} (payment)", "amount": tds,
                                  "bank": " ".join(t for t in (account.get("bank_name"), (account.get("account_no") or "")[-4:]) if t)})
        # Salary TDS: the slip's own line, cut on the last day of the salary month; its deposits and cancels (the TDS Register reads the same lines)
        lines, moves = await salary_tds.positions(self.user, self.end, self.book.sites)
        staff = await self.load_parties({x["party_id"] for x in lines})
        self.salary_tds = [{**x, "party": (staff.get(x["party_id"]) or {}).get("name") or x["staff_name"], "pan": (staff.get(x["party_id"]) or {}).get("pan") or "",
                            "linked": x["party_id"] in staff} for x in lines]
        self.salary_tds_moves = []
        for m in moves:
            account = accounts.get(m.get("bank_account_id")) or {}
            if m["deposit_date"] >= self.start and m["lines"]:
                self.salary_tds_moves.append({
                    "date": m["deposit_date"], "no": m.get("deposit_no") or "", "ref": m.get("reference") or "", "kind": "Cancel" if m["cancel"] else "Deposit",
                    "party": ", ".join(f"{x.get('staff_name') or ''} ({salary_tds.month_label(x['month'])})" for x in m["lines"]), "amount": m["amount"],
                    "bank": " ".join(t for t in (account.get("bank_name"), (account.get("account_no") or "")[-4:]) if t), "whole": m["whole"]})

    def invoice(self, r):
        doc, party = self.bills.get(r["id"]) or {}, self.parties.get(r["pid"]) or {}
        state = tax.state_of(party.get("gstin"))
        lines, round_off = tax.rate_lines(doc) if doc else ([(None, r["taxable"], r["gst"])], 0.0)
        taxed = sorted({rate for rate, _, gst in lines if gst})
        rate = tax.rate_text(taxed[0]) if len(taxed) == 1 else "Mixed" if taxed else "No GST"
        return {"date": r["date"], "invoice": doc.get("supplier_invoice_no") or "", "ref": r["ref"], "party": r["party"], "gstin": tax.clean(party.get("gstin")),
                "state": state[1] if state else "", "site": r["site"], "taxable": r["taxable"], "rate": rate, **tax.split(r["gst"], self.own_state, state and state[0]),
                "gst": r["gst"], "amount": r["amount"], "status": (r["status"] or "").capitalize(), "lines": lines, "round_off": round_off, "pid": r["pid"]}


# ── the reports ───────────────────────────────────────────────────────────────

GST_COLS = [("cgst", "CGST"), ("sgst", "SGST"), ("igst", "IGST")]


def gst_cols(rows):
    return [b.col(k, label, R) for k, label in GST_COLS] + ([b.col("unsplit", "GST not split", R)] if any(r.get("unsplit") for r in rows) else [])


def to_fix(d):
    """What the Owner should put right so the CA's sheets are complete."""
    reg = d.register
    no_gstin = {r["party"] for r in reg if r["gst"] and not r["state"]}
    no_invoice = sum(1 for r in reg if not r["invoice"])
    no_pan = {r["party"] for key in ("subcontractor", "labour") for r in d.rows[key] if r["pid"] and not (d.parties.get(r["pid"]) or {}).get("pan")}
    return [
        not d.own["gstin"] and "The company GSTIN is not saved, so GST cannot be split into CGST + SGST or IGST. The Owner can save it in Audit (CA) › Share with CA.",
        no_gstin and f"{b.many(len(no_gstin), 'party', 'parties')} with GST bills have no valid GSTIN in Party master: {', '.join(sorted(no_gstin)[:8])}{' …' if len(no_gstin) > 8 else ''}",
        no_invoice and f"{b.many(no_invoice, 'bill')} of {len(reg)} have no supplier invoice number. It can be typed on the Bill (optional box).",
        no_pan and f"{b.many(len(no_pan), 'subcontractor / labour party', 'subcontractor / labour parties')} have no PAN in Party master: {', '.join(sorted(no_pan)[:8])}{' …' if len(no_pan) > 8 else ''}",
        d.tds_left["bills"] and f"{b.many(d.tds_left['bills'], 'bill')} with Individual TDS {'is' if d.tds_left['bills'] == 1 else 'are'} not In Audit, so the TDS sheet leaves "
                                f"{'it' if d.tds_left['bills'] == 1 else 'them'} out. Turn the Audit switch ON on the bill.",
        *salary_tds_to_fix(d),
    ]


def salary_tds_to_fix(d):
    cut = [x for x in d.salary_tds if x["date"] >= d.start]
    names = lambda rows: (lambda found: f"{', '.join(found[:8])}{' …' if len(found) > 8 else ''}")(sorted({x["party"] for x in rows}))  # noqa: E731
    no_pan, loose = [x for x in cut if x["linked"] and not x["pan"]], [x for x in cut if not x["linked"]]
    waiting = [x for x in d.salary_tds if x["due"] > 0 and not x["checked"]]
    return [
        no_pan and f"{b.many(len({x['party_id'] for x in no_pan}), 'staff member')} with Salary TDS {'has' if len({x['party_id'] for x in no_pan}) == 1 else 'have'} no PAN: "
                   f"{names(no_pan)}. It can be typed in the Staff form (optional box).",
        loose and f"{b.many(len({x['party_id'] for x in loose}), 'staff record')} with Salary TDS {'is' if len({x['party_id'] for x in loose}) == 1 else 'are'} not linked to an "
                  f"Individual, so no PAN can be shown: {names(loose)}.",
        waiting and f"{b.many(len(waiting), 'salary slip')} with Salary TDS {b.fmt(money(sum(x['due'] for x in waiting)), 'money', 'exact')} "
                    f"{'is' if len(waiting) == 1 else 'are'} waiting in Checking; Salary TDS can be deposited only after the slip is checked.",
    ]


def salary_tds_staff(d):
    """Staff-wise Salary TDS of the period: to deposit before it, cut in it, deposited in it (a cancel is a minus) and still to deposit."""
    people = {}
    for x in d.salary_tds:
        g = people.setdefault(x["party_id"], {"party": x["party"], "pan": x["pan"] or "Not given", "opening": 0.0, "entries": 0, "gross": 0.0, "tds": 0.0, "paid": 0.0})
        g["paid"] += sum(e["amount"] for e in x["events"] if e["date"] >= d.start)
        if x["date"] < d.start:
            g["opening"] += x["tds"] - sum(e["amount"] for e in x["events"] if e["date"] < d.start)
        else:
            g["entries"], g["gross"], g["tds"] = g["entries"] + 1, g["gross"] + x["gross"], g["tds"] + x["tds"]
    rows = [{**g, **{k: money(g[k]) for k in ("opening", "gross", "tds", "paid")}, "due": money(g["opening"] + g["tds"] - g["paid"])} for g in people.values()]
    return sorted((g for g in rows if g["entries"] or g["opening"] or g["paid"]), key=lambda g: (-g["due"], -g["tds"], g["party"].lower()))


def summary(d):
    rows, reg = d.rows, d.register
    govt, paid = rows["govt"], [r for key in PAID for r in rows[key]]
    due = money(sum(x["tds"] for x in d.tds_held) - sum(x["amount"] for x in d.tds_paid))
    salary_due = money(sum(x["due"] for x in d.salary_tds))
    months = sorted({month(r) for key in USED for r in rows[key]})
    pick = lambda key, m, field="amount": money(sum(r.get(field) or 0 for r in rows[key] if month(r) == m))  # noqa: E731
    table = [{"month": m, "bills": pick("bills", m), "gst": pick("bills", m, "gst"),
              "parties": money(pick("supplier", m) + pick("subcontractor", m) + pick("labour", m) + pick("p2", m)), "expenses": pick("expenses", m), "salary": pick("salary", m),
              "finance": money(pick("loan", m) + pick("bg", m)), "gross": pick("govt", m, "gross"), "tds": pick("govt", m, "tds"), "gst_cut": pick("govt", m, "gst"),
              "net": pick("govt", m)} for m in months]
    cols = [b.col("month", "Month", "month"), b.col("bills", "Bills with GST", R), b.col("gst", "Input GST", R), b.col("parties", "Party payments", R),
            b.col("expenses", "Expenses", R), b.col("salary", "Salary", R), b.col("finance", "Loan + BG", R), b.col("gross", "Govt gross", R),
            b.col("tds", "Govt TDS cut", R), b.col("gst_cut", "GST cut by Govt", R), b.col("net", "Govt net received", R)]
    fix = [x for x in to_fix(d) if x]
    return b.section("summary", "Summary", "The whole position on one page", [
        b.tiles([b.tile("Bills with GST", total(rows["bills"]), sub=f"{len(reg)} bills"), b.tile("GST input credit", money(total(reg, "gst") + total(rows["bg"], "gst")), sub="bills + BG charges"),
                 b.tile("Money paid (in Audit)", total(paid), sub=f"{len(paid)} entries"), b.tile("Govt receipts, gross", total(govt, "gross"), sub=f"net received {b.fmt(total(govt), 'money', 'exact')}"),
                 b.tile("Govt TDS", total(govt, "tds"), sub="cut from our receipts"), b.tile("GST with Govt", total(govt, "gst"), sub="cut from our receipts"),
                 b.tile("Retention held by Govt", total(govt, "retention")), b.tile("Individual TDS still to deposit", due, sub="cut on party bills and payments"),
                 *([b.tile("Salary TDS still to deposit", salary_due, sub="cut on staff salary slips")] if d.salary_tds else [])]),
        b.columns("Month by month", [b.fmt(m, "month") for m in months], [("Bills with GST", [x["bills"] for x in table]), ("Party payments", [x["parties"] for x in table]),
                                                                         ("Govt net received", [x["net"] for x in table])]),
        b.table("Month-wise summary", cols, table, total={"month": "", **sums(table, [c["key"] for c in cols[1:]])}),
        b.facts([*bank_facts(d),
                 ("Company GSTIN", " · ".join(x for x in (d.own["gstin"], d.own["state"]) if x) or "Not saved")], "Checks"),
        fix and b.heading("To put right"), fix and b.bullets(fix),
    ])


def bank_facts(d):
    """The Bank Book check line(s): shown only when the bank totals tie; P2 bank / UPI money (not in Audit) is named apart."""
    if not d.bank_tie:
        return []
    line = "Every bank entry of the period is in this book; the totals match the Bank Book"
    if not d.p2_bank:
        return [("Bank Book check", line)]
    return [("Bank Book check", f"{line} (with the P2 money received in bank below)"),
            ("P2 money received in bank", (f"{b.fmt(d.p2_bank, 'money', 'exact')} came into bank as P2 collections (bank / UPI). P2 money is not in Audit, "
                                           "so it is not in this book's heads; the Bank Book has it."))]


def gst_register(d):
    reg, own = d.register, d.own
    split_cols = gst_cols(reg)
    keys = ["taxable", *(c["key"] for c in split_cols), "amount"]
    parties = {}
    for r in reg:
        g = parties.setdefault((r["party"], r["gstin"]), {"party": r["party"], "gstin": r["gstin"] or "Not given", "state": r["state"], "entries": 0, **{k: 0.0 for k in keys}})
        g["entries"] += 1
        for k in keys:
            g[k] += r.get(k) or 0
    by_party = sorted(({**g, **{k: money(g[k]) for k in keys}} for g in parties.values()), key=lambda g: -g["amount"])
    rates = {}
    for r in reg:
        for rate, base, gst in r["lines"]:
            row = rates.setdefault(tax.rate_text(rate), [rate if rate is not None else 999, 0.0, 0.0])
            row[1], row[2] = row[1] + base, row[2] + gst
        if r["round_off"]:
            row = rates.setdefault("Round off", [1000, 0.0, 0.0])
            row[1] += r["round_off"]
    by_rate = [{"rate": name, "taxable": money(base), "gst": money(gst)} for name, (_, base, gst) in sorted(rates.items(), key=lambda x: x[1][0])]
    challans = [{"date": r["date"], "ref": r["ref"], "party": r["party"], "gstin": r["gstin"], "site": r["site"], "taxable": r["taxable"], "gst": r["gst"], "amount": r["amount"]}
                for r in d.rows["challans"]]
    money_cols = [b.col("taxable", "Taxable value", R), *split_cols, b.col("amount", "Invoice value", R)]
    return b.section("gst_register", "GST Purchase Register", "Every GST bill, GSTIN-wise and invoice-wise", [
        b.tiles([b.tile("Bills", len(reg), "count"), b.tile("Taxable value", total(reg, "taxable")), b.tile("CGST", total(reg, "cgst")), b.tile("SGST", total(reg, "sgst")),
                 b.tile("IGST", total(reg, "igst")), *([b.tile("GST not split", total(reg, "unsplit"), sub="state not known")] if total(reg, "unsplit") else []),
                 b.tile("Total GST", total(reg, "gst")), b.tile("Invoice value", total(reg))]),
        b.table("GSTIN-wise summary", [b.col("party", "Party"), b.col("gstin", "GSTIN"), b.col("state", "State"), b.col("entries", "Bills", "count"), *money_cols], by_party,
                total={"party": "Total", "entries": len(reg), **sums(reg, keys)}),
        b.table("Rate-wise summary", [b.col("rate", "GST rate"), b.col("taxable", "Taxable value", R), b.col("gst", "GST", R)], by_rate,
                total={"rate": "Total", "taxable": total(reg, "taxable"), "gst": total(reg, "gst")}),
        b.table("Invoice-wise register", [b.col("date", "Date", "date"), b.col("invoice", "Supplier invoice no"), b.col("ref", "Our bill no"), b.col("party", "Party"),
                                          b.col("gstin", "GSTIN"), b.col("state", "State"), b.col("site", "Site"), b.col("taxable", "Taxable value", R), b.col("rate", "GST rate"),
                                          *split_cols, b.col("amount", "Invoice value", R), b.col("status", "Checking")],
                reg, total={"date": "", "party": "Total", **sums(reg, keys)},
                note=("Same state as the company = CGST + SGST in halves; another state = IGST. The state is read from the first two digits of the GSTIN. "
                      f"Company GSTIN: {own['gstin'] or 'not saved'}. A bill is listed here when it has GST or its Audit switch is ON.")),
        challans and b.heading("Challans with GST, bill not made yet"),
        challans and b.table("Challans waiting for a bill", [b.col("date", "Date", "date"), b.col("ref", "Challan no"), b.col("party", "Party"), b.col("gstin", "GSTIN"),
                                                             b.col("site", "Site"), b.col("taxable", "Value before GST", R), b.col("gst", "GST", R), b.col("amount", "Total", R)],
                             challans, total={"party": "Total", **sums(challans, ["taxable", "gst", "amount"])},
                             note="A challan is not a tax invoice. These are not counted in the register above."),
    ])


def gst_balance(d):
    reg, bg, govt = d.register, d.rows["bg"], [r for r in d.rows["govt"] if r.get("gst")]
    split_cols = gst_cols(reg)
    keys = [c["key"] for c in split_cols]
    months = sorted({r["date"][:7] for r in reg} | {month(r) for r in bg if r.get("gst")} | {month(r) for r in govt})
    table = []
    for m in months:
        row = {"month": m, **sums([r for r in reg if r["date"][:7] == m], keys), "bg": total([r for r in bg if month(r) == m], "gst"),
               "cut": total([r for r in govt if month(r) == m], "gst")}
        table.append({**row, "amount": money(sum(row[k] for k in (*keys, "bg", "cut")))})
    sites = [{"site": site or "No site", **g} for site, g in grouped(govt, lambda r: r["site"], ("gross", "gst")).items()]
    all_keys = [*keys, "bg", "cut", "amount"]
    credit = money(total(reg, "gst") + total(bg, "gst"))
    return b.section("gst_balance", "GST with Govt", "Input credit on purchases and GST the Govt cut from our receipts", [
        b.tiles([b.tile("Input credit on bills", total(reg, "gst"), sub=f"CGST {b.fmt(total(reg, 'cgst'), 'money', 'exact')} · SGST {b.fmt(total(reg, 'sgst'), 'money', 'exact')} · IGST {b.fmt(total(reg, 'igst'), 'money', 'exact')}"),
                 b.tile("GST on BG charges", total(bg, "gst"), sub="bank's invoice"), b.tile("GST cut by Govt", total(govt, "gst"), sub="from our receipts"),
                 b.tile("Total in the company's favour", money(credit + total(govt, "gst")))]),
        b.table("Month-wise", [b.col("month", "Month", "month"), *split_cols, b.col("bg", "GST on BG charges", R), b.col("cut", "GST cut by Govt", R), b.col("amount", "Total", R)],
                table, total={"month": "", **sums(table, all_keys)}),
        sites and b.table("GST cut by Govt, site-wise", [b.col("site", "Site"), b.col("entries", "Receipts", "count"), b.col("gross", "Gross", R), b.col("gst", "GST cut", R)],
                          sites, total={"site": "Total", **sums(sites, ["entries", "gross", "gst"])}),
        b.note("GST payable on the company's own RA bills is not entered in SitePe. This report shows only what stands in the company's favour: "
               "the input credit of the GST Purchase Register and the GST the Govt cut while paying."),
    ])


def tds_balance(d):
    govt = [r for r in d.rows["govt"] if r.get("tds")]
    quarters = [{"quarter": q, **g} for q, g in grouped(govt, lambda r: quarter(r["date"]), ("gross", "tds")).items()]
    sites = [{"site": site or "No site", **g} for site, g in grouped(govt, lambda r: r["site"], ("gross", "tds")).items()]
    parties = {}
    for x in d.tds_held:
        g = parties.setdefault(x["party_id"], {"party": x["party"], "pan": x["pan"] or "Not given", "opening": 0.0, "entries": 0, "bill": 0.0, "tds": 0.0, "paid": 0.0})
        if x["date"] < d.start:
            g["opening"] += x["tds"]
        else:
            g["entries"], g["bill"], g["tds"] = g["entries"] + (0 if x.get("payment") else 1), g["bill"] + x["bill"], g["tds"] + x["tds"]
    for x in d.tds_paid:
        g = parties[x["party_id"]]
        g["opening" if x["date"] < d.start else "paid"] += -x["amount"] if x["date"] < d.start else x["amount"]
    held = sorted(({**g, **{k: money(g[k]) for k in ("opening", "bill", "tds", "paid")}, "due": money(g["opening"] + g["tds"] - g["paid"])} for g in parties.values()),
                  key=lambda g: -g["due"])
    deposits = [x for x in d.tds_paid if x["date"] >= d.start]
    on_pay = [x for x in d.tds_held if x.get("payment") and x["date"] >= d.start]
    keys = ["opening", "bill", "tds", "paid", "due"]
    staff, moves = salary_tds_staff(d), d.salary_tds_moves
    staff_keys = ["opening", "gross", "tds", "paid", "due"]
    split = [m for m in moves if not m["whole"]]
    return b.section("tds_balance", "TDS with Govt", "Govt TDS: cut by Govt from our receipts · Individual TDS: we cut on party bills and payments"
                     + (" · Salary TDS: we cut on staff salary slips" if staff else ""), [
        b.tiles([b.tile("Govt TDS cut", total(govt, "tds"), sub="to claim in the return"), b.tile("Individual TDS we cut", total(held, "tds"), sub="bills + payments, in this period"),
                 b.tile("Individual TDS deposited", total(held, "paid"), sub="in this period"), b.tile("Individual TDS still to deposit", total(held, "due"), sub=f"as on {day_text(d.end)}"),
                 *([b.tile("Salary TDS we cut", total(staff, "tds"), sub="salary slips, in this period"), b.tile("Salary TDS deposited", total(staff, "paid"), sub="in this period"),
                    b.tile("Salary TDS still to deposit", total(staff, "due"), sub=f"as on {day_text(d.end)}")] if staff else [])]),
        b.heading("Govt TDS: cut by Govt from our receipts"),
        b.table("Quarter-wise", [b.col("quarter", "Quarter"), b.col("entries", "Receipts", "count"), b.col("gross", "Gross", R), b.col("tds", "Govt TDS cut", R)], quarters,
                total={"quarter": "Total", **sums(quarters, ["entries", "gross", "tds"])}),
        b.table("Site-wise", [b.col("site", "Site"), b.col("entries", "Receipts", "count"), b.col("gross", "Gross", R), b.col("tds", "Govt TDS cut", R)], sites,
                total={"site": "Total", **sums(sites, ["entries", "gross", "tds"])}),
        b.table("Receipt-wise", [b.col("date", "Date", "date"), b.col("ref", "Receipt no"), b.col("ra_bill", "RA bill"), b.col("site", "Site"), b.col("gross", "Gross", R),
                                 b.col("tds", "Govt TDS cut", R), b.col("amount", "Net received", R)], govt, total={"site": "Total", **sums(govt, ["gross", "tds", "amount"])}),
        b.heading("Individual TDS: we cut on party bills and payments"),
        b.table("Party-wise", [b.col("party", "Party"), b.col("pan", "PAN"), b.col("opening", "To deposit before this period", R), b.col("entries", "Bills", "count"),
                               b.col("bill", "Bill amount", R), b.col("tds", "Individual TDS cut", R), b.col("paid", "Individual TDS deposited", R), b.col("due", "Still to deposit", R)], held,
                total={"party": "Total", **sums(held, ["entries", *keys])}, note="Only bills that are in Audit are counted."),
        deposits and b.table("Individual TDS deposited in this period", [b.col("date", "Date", "date"), b.col("ref", "Reference"), b.col("bill_no", "Bill no"), b.col("party", "Party"),
                                                              b.col("bank", "Bank"), b.col("amount", "Amount", R)], deposits, total={"party": "Total", "amount": total(deposits)}),
        d.tds_left["bills"] and b.note(
            f"Not counted above: {b.many(d.tds_left['bills'], 'bill')} with Individual TDS {b.fmt(d.tds_left['tds'], 'money', 'exact')} that {'is' if d.tds_left['bills'] == 1 else 'are'} not In Audit"
            + (f"; Individual TDS deposited on {'it' if d.tds_left['bills'] == 1 else 'them'} in this period {b.fmt(d.tds_left['paid'], 'money', 'exact')} "
               f"({b.many(d.tds_left['deposits'], 'deposit')}, listed in 'FD placed and Individual TDS deposited')" if d.tds_left["deposits"] else "")
            + ". To count a bill here, turn its Audit switch ON."),
        on_pay and b.note(f"Included above: Individual TDS cut on payments (Payment + Individual TDS / Only Individual TDS), {b.many(len(on_pay), 'entry', 'entries')} "
                          f"{b.fmt(money(sum(x['tds'] for x in on_pay)), 'money', 'exact')}. It is cut and deposited the same day, so nothing of it stays to deposit."),
        staff and b.heading("Salary TDS: we cut on staff salary slips"),
        staff and b.table("Staff-wise", [b.col("party", "Staff"), b.col("pan", "PAN"), b.col("opening", "To deposit before this period", R), b.col("entries", "Slips", "count"),
                                         b.col("gross", "Gross salary", R), b.col("tds", "Salary TDS cut", R), b.col("paid", "Salary TDS deposited", R),
                                         b.col("due", "Still to deposit", R)], staff, total={"party": "Total", **sums(staff, ["entries", *staff_keys])},
                          note="Cut on the last day of the salary month, whether or not the salary is paid yet. Not counted in the Individual TDS figures above."),
        moves and b.table("Salary TDS deposited in this period", [b.col("date", "Date", "date"), b.col("no", "Deposit no"), b.col("ref", "Challan reference"), b.col("kind", "Type"),
                                                                  b.col("party", "Staff (salary month)"), b.col("bank", "Bank"), b.col("amount", "Amount", R)], moves,
                          total={"party": "Total", "amount": total(moves)}, note="A cancelled deposit stays, with its own minus line. Bank lines are in 'FD placed and Individual TDS deposited'."),
        split and b.note(f"{b.many(len(split), 'Salary TDS deposit')} above also {'carries' if len(split) == 1 else 'carry'} staff of sites outside this view; "
                         "only the staff of the chosen sites are counted here, and such a deposit's bank line is not in this site view."),
        not (govt or held or staff) and b.note("No TDS in this period."),
    ])


def tax_credit(d):
    """Owner plan 1E.6: Income Tax (TDS) FY-wise and GST month-wise, read only from this book's own In Audit entries of the period
    (what the Owner left out, or a day outside the period, never reaches a CA). Tax bana stays with the Owner (Tax Office)."""
    it, gst_office = office_id(d.cid, "income_tax"), office_id(d.cid, "gst")
    govt, paid = d.rows["govt"], d.rows["supplier"]
    fy_of = lambda day: (lambda y: f"{y}-{str(y + 1)[2:]}")(int(day[:4]) if day[5:7] >= "04" else int(day[:4]) - 1)  # noqa: E731
    fys, months, entries = {}, {}, []
    fy_row = lambda fy: fys.setdefault(fy, {"fy": fy, "entries": 0, "credit": 0.0, "paid": 0.0, "it_refund": 0.0, "gst_refund": 0.0})  # noqa: E731
    gst_row = lambda m: months.setdefault(m, {"month": m, "deposited": 0.0, "govt_cut": 0.0, "itc": 0.0, "itc_no_gstin": 0.0})  # noqa: E731
    PART = {"deposited": "We deposited", "govt_cut": "Govt cut (GST TDS)", "itc": "Supplier bill ITC (GSTIN)", "itc_no_gstin": "ITC, party without GSTIN"}

    def gst_add(r, part, amount, party, link=None, m=None):
        m = m or month(r)
        gst_row(m)[part] += amount
        entries.append({"month": m, "part": PART[part], "date": r["date"], "ref": r.get("ref") or "", "party": party, "amount": amount, "link": link or r.get("link")})
    for r in govt:
        if r.get("tds"):
            g = fy_row(fy_of(r["date"]))
            g["entries"], g["credit"] = g["entries"] + 1, g["credit"] + r["tds"]
        if r.get("gst"):
            gst_add(r, "govt_cut", r["gst"], r.get("ra_bill") or "Govt receipt")
    for r in paid:
        if r["pid"] == it:   # a tax payment counts in its saved tax FY / GST month, as in Tax Office
            fy_row((r.get("tax_period") or "")[:7] or fy_of(r["date"]))["paid"] += r["amount"]
        elif r["pid"] == gst_office:
            gst_add(r, "deposited", r["amount"], "GST office", m=(r.get("tax_period") or "")[:7] or None)
    for r in d.rows["received"]:   # a refund counts in the FY it belongs to (else the FY it came in)
        if r.get("source") in ("Income Tax Refund", "GST Refund"):
            fy_row(r.get("refund_fy") or fy_of(r["date"]))["it_refund" if r["source"] == "Income Tax Refund" else "gst_refund"] += r["amount"]
    for r in d.register:
        if r["gst"] and (r["status"] or "").lower() != "rejected":
            gst_add(r, "itc" if r["state"] else "itc_no_gstin", r["gst"], r["party"])
    keys = ["deposited", "govt_cut", "itc", "itc_no_gstin"]
    fy_rows = [{**g, **{k: money(g[k]) for k in ("credit", "paid", "it_refund", "gst_refund")}} for _, g in sorted(fys.items())]
    gst = [{**g, **{k: money(g[k]) for k in keys}} for _, g in sorted(months.items())]
    entries = [{**e, "amount": money(e["amount"])} for e in sorted(entries, key=lambda e: (e["month"], e["part"], e["date"], e["ref"]))]
    return b.section("tax_credit", "Tax Credit", "Income Tax (TDS) FY-wise and GST month-wise, from the In Audit entries of this period", [
        b.tiles([b.tile("Govt TDS credit", total(fy_rows, "credit"), sub="cut from our receipts"), b.tile("Income Tax deposited", total(fy_rows, "paid"), sub="tax payments"),
                 b.tile("GST we deposited", total(gst, "deposited"), sub="GST payments"), b.tile("GST cut by Govt", total(gst, "govt_cut"), sub="from our receipts"),
                 b.tile("Supplier bill ITC", total(gst, "itc"), sub="party with GSTIN"), b.tile("ITC, party without GSTIN", total(gst, "itc_no_gstin"), sub="shown apart")]),
        b.heading("Income Tax (TDS): FY-wise"),
        b.table("FY-wise", [b.col("fy", "FY"), b.col("entries", "Receipts", "count"), b.col("credit", "Govt TDS credit", R), b.col("paid", "Income Tax deposited", R),
                            b.col("it_refund", "Income Tax refund received", R), b.col("gst_refund", "GST refund received", R)], fy_rows,
                total={"fy": "Total", **sums(fy_rows, ["entries", "credit", "paid", "it_refund", "gst_refund"])},
                note="Only the days of this period, FY by FY. A refund is shown in the FY it belongs to."),
        b.heading("GST: month-wise"),
        b.table("Month-wise", [b.col("month", "Month", "month"), b.col("deposited", "We deposited", R), b.col("govt_cut", "Govt cut (GST TDS)", R),
                               b.col("itc", "Supplier bill ITC (GSTIN)", R), b.col("itc_no_gstin", "ITC, party without GSTIN", R)], gst,
                total={"month": "", **sums(gst, keys)}),
        b.heading("GST: the entries behind each month"),
        b.table("GST entries", [b.col("month", "Month", "month"), b.col("part", "Part"), b.col("date", "Date", "date"), b.col("ref", "No"), b.col("party", "Party / RA bill / challan"),
                                b.col("amount", "GST", R)], entries, total={"month": "", **sums(entries, ["amount"])}),
        b.note("Only information. A deposit is counted on its payment date. ITC is the GST of the bills in the GST Purchase Register (a Rejected bill is left out); "
               "a party without a valid GSTIN is shown apart. A Govt receipt's TDS / GST was kharcha on the receipt date; here it is only the tax credit."),
        not (fy_rows or gst) and b.note("No tax credit in this period."),
    ])


def party_payments(d):
    heads, groups = (("supplier", "Supplier / other"), ("subcontractor", "Subcontractor"), ("labour", "Labour"), ("p2", "P2 supplier")), {}
    for key, label in heads:
        for r in d.rows[key]:
            groups.setdefault((r["pid"] or r["party"], label), []).append(r)
    table = []
    for (_, label), rows in groups.items():
        party = d.parties.get(rows[0]["pid"]) or {}
        table.append({"party": rows[0]["party"] or "Not named", "kind": label, "pan": party.get("pan") or "", "gstin": tax.clean(party.get("gstin")), **mode_row(rows)})
    table.sort(key=lambda g: -g["amount"])
    every = [r for key, _ in heads for r in d.rows[key]]
    return b.section("party_payments", "Party-wise payments", "What each supplier, subcontractor and labour party was paid", [
        b.tiles([b.tile(label, total(d.rows[key]), sub=b.many(len(d.rows[key]), "payment")) for key, label in heads if key != "p2" or d.rows[key]]
                + [b.tile("All party payments", total(every))]),
        b.bars("Largest parties", [(g["party"], g["amount"]) for g in table], limit=15),
        b.table("Party-wise", [b.col("party", "Party"), b.col("kind", "Type"), b.col("pan", "PAN"), b.col("gstin", "GSTIN"), b.col("entries", "Payments", "count"), *mode_cols(table)],
                table, total={"party": "Total", **sums(table, MODE_KEYS)},
                note="Suppliers and other parties: only payments from a bank account. Subcontractor and labour: every payment, taken as inclusive of GST."
                     + (" P2 supplier: the bill amount of each P2 deal, sent from the P2 account." if d.rows["p2"] else "")),
    ])


def expenses(d):
    rows = d.rows["expenses"]
    cats = sorted(({"kind": kind or "Other", **mode_row(group)} for kind, group in _lists(rows, lambda r: r["kind"]).items()), key=lambda g: -g["amount"])
    months = [{"month": m, **mode_row(group)} for m, group in sorted(_lists(rows, month).items())]
    keys = MODE_KEYS
    return b.section("expenses", "Expenses", "Daily Kharch and category spend, head by head", [
        b.tiles([b.tile("Expenses in Audit", total(rows), sub=b.many(len(rows), "entry", "entries")), b.tile("From bank", by_mode(rows)[BANK]),
                 b.tile("In cash", by_mode(rows)[CASH]), b.tile("From wallets", by_mode(rows)[WALLET])]),
        b.donut("By category", [(g["kind"], g["amount"]) for g in cats], center="expenses"),
        b.table("Category-wise", [b.col("kind", "Category"), b.col("entries", "Entries", "count"), *mode_cols(cats)], cats, total={"kind": "Total", **sums(cats, keys)}),
        b.table("Month-wise", [b.col("month", "Month", "month"), b.col("entries", "Entries", "count"), *mode_cols(months)], months, total={"month": "", **sums(months, keys)}),
    ])


def _lists(rows, key):
    out = {}
    for r in rows:
        out.setdefault(key(r), []).append(r)
    return out


def salary(d):
    rows = d.rows["salary"]
    people = []
    for name, group in _lists(rows, lambda r: r["party"] or "Not named").items():
        advance = [r for r in group if r["kind"] == "Staff advance"]
        people.append({"party": name, "entries": len(group), "salary": money(total(group) - total(advance)), "advance": total(advance), "amount": total(group)})
    people.sort(key=lambda g: -g["amount"])
    months = [{"month": m, "entries": len(group), "amount": total(group)} for m, group in sorted(_lists(rows, month).items())]
    return b.section("salary", "Salary and staff advance", "What was paid to staff from a bank account", [
        b.tiles([b.tile("Paid to staff", total(rows), sub=b.many(len(rows), "payment")), b.tile("Salary", total(people, "salary")), b.tile("Staff advance", total(people, "advance")),
                 b.tile("Staff paid", len(people), "count")]),
        b.table("Staff-wise", [b.col("party", "Staff"), b.col("entries", "Payments", "count"), b.col("salary", "Salary", R), b.col("advance", "Advance", R), b.col("amount", "Total", R)],
                people, total={"party": "Total", **sums(people, ["entries", "salary", "advance", "amount"])}, note="Only salary and advance paid from a bank account are in Audit."),
        b.table("Month-wise", [b.col("month", "Month", "month"), b.col("entries", "Payments", "count"), b.col("amount", "Paid", R)], months,
                total={"month": "", **sums(months, ["entries", "amount"])}),
    ])


def govt(d):
    rows, other = d.rows["govt"], d.rows["received"]
    fields = ("gross", "tds", "gst", "retention", "other", "amount")
    money_cols = [b.col("gross", "Gross", R), b.col("tds", "Govt TDS", R), b.col("gst", "GST", R), b.col("retention", "Retention", R), b.col("other", "Other deduction", R),
                  b.col("amount", "Net received", R)]
    sites = [{"site": site or "No site", **g} for site, g in grouped(rows, lambda r: r["site"], fields).items()]
    months = [{"month": m, **g} for m, g in sorted(grouped(rows, month, fields).items())]
    kinds = [{"kind": kind, **g} for kind, g in grouped(other, lambda r: r["kind"]).items()]
    keys = ["entries", *fields]
    return b.section("govt", "Govt receipts", "Every Govt receipt with its deductions, and other money received in bank", [
        b.tiles([b.tile("Gross", total(rows, "gross"), sub=b.many(len(rows), "receipt")), b.tile("Govt TDS cut", total(rows, "tds")), b.tile("GST cut", total(rows, "gst")),
                 b.tile("Retention held", total(rows, "retention")), b.tile("Other deduction", total(rows, "other")), b.tile("Net received", total(rows)),
                 b.tile("Other money received in bank", total(other), sub=b.many(len(other), "entry", "entries"))]),
        b.table("Site-wise", [b.col("site", "Site"), b.col("entries", "Receipts", "count"), *money_cols], sites, total={"site": "Total", **sums(sites, keys)}),
        b.table("Month-wise", [b.col("month", "Month", "month"), b.col("entries", "Receipts", "count"), *money_cols], months, total={"month": "", **sums(months, keys)}),
        b.table("Receipt-wise register", [b.col("date", "Date", "date"), b.col("ref", "Receipt no"), b.col("ra_bill", "RA bill"), b.col("kind", "Type"), b.col("site", "Site"),
                                          *money_cols, b.col("bank", "Bank")], rows, total={"site": "Total", **sums(rows, fields)}),
        kinds and b.heading("Other money received in bank"),
        kinds and b.table("By type", [b.col("kind", "Type"), b.col("entries", "Entries", "count"), b.col("amount", "Amount", R)], kinds,
                          total={"kind": "Total", **sums(kinds, ["entries", "amount"])}),
        other and b.table("Entry-wise", [b.col("date", "Date", "date"), b.col("ref", "No"), b.col("kind", "Type"), b.col("party", "From"), b.col("bank", "Bank"),
                                         b.col("amount", "Amount", R), b.col("detail", "Remarks")], other, total={"party": "Total", "amount": total(other)}),
    ])


def bank(d):
    paid = [(key, r) for key in PAID for r in d.rows[key] if r["mode"] == BANK]
    got = [(key, r) for key in ("govt", "received") for r in d.rows[key] if r["mode"] == BANK]
    accounts = {}
    for side, pairs in (("paid", paid), ("received", got)):
        for _, r in pairs:
            g = accounts.setdefault(r["bank"] or "Bank not named", {"paid": 0.0, "received": 0.0, "entries": 0})
            g[side], g["entries"] = g[side] + r["amount"], g["entries"] + 1
    table = [{"bank": name, "entries": g["entries"], "received": money(g["received"]), "paid": money(g["paid"]), "net": money(g["received"] - g["paid"])}
             for name, g in sorted(accounts.items())]
    heads = lambda pairs: [{"section": TITLES[key], "entries": len(group), "amount": total([r for _, r in group])}  # noqa: E731
                           for key, group in _lists(pairs, lambda x: x[0]).items()]
    out, come = heads(paid), heads(got)
    return b.section("bank", "Bank summary", "Bank entries of this book, account by account", [
        b.tiles([b.tile("Received in bank", total(table, "received")), b.tile("Paid from bank", total(table, "paid")), b.tile("Net", total(table, "net")),
                 b.tile("Bank accounts used", len(table), "count")]),
        b.table("Account-wise", [b.col("bank", "Bank account"), b.col("entries", "Entries", "count"), b.col("received", "Received", R), b.col("paid", "Paid", R), b.col("net", "Net", R)],
                table, total={"bank": "Total", **sums(table, ["entries", "received", "paid", "net"])}),
        b.table("Paid from bank, by head", [b.col("section", "Head"), b.col("entries", "Entries", "count"), b.col("amount", "Amount", R)], out,
                total={"section": "Total", **sums(out, ["entries", "amount"])}),
        b.table("Received in bank, by head", [b.col("section", "Head"), b.col("entries", "Entries", "count"), b.col("amount", "Amount", R)], come,
                total={"section": "Total", **sums(come, ["entries", "amount"])}),
        d.bank_tie and b.facts(bank_facts(d)),
    ])


def loans(d):
    loan, bg, out, got = d.rows["loan"], d.rows["bg"], d.rows["other_out"], d.rows["received"]
    lenders = [{"party": name or "Lender not named", "ref": ref, **g} for (name, ref), g in grouped(loan, lambda r: (r["party"], r["ref"]), ("principal", "interest", "amount")).items()]
    bgs = [{"ref": ref or "BG not numbered", **g} for ref, g in grouped(bg, lambda r: r["ref"], ("base", "gst", "amount")).items()]
    other = [{"kind": kind, "side": side, **g} for side, rows in (("Paid", out), ("Received", got)) for kind, g in grouped(rows, lambda r: r["kind"]).items()]
    return b.section("loans", "Loans, BG and FD", "Loan repayment with interest, BG charges and FD movement", [
        b.tiles([b.tile("Loan principal repaid", total(loan, "principal")), b.tile("Interest paid", total(loan, "interest")), b.tile("BG charges", total(bg, "base")),
                 b.tile("GST on BG charges", total(bg, "gst")), b.tile("FD placed", total([r for r in out if r["kind"] == "FD placed"])),
                 b.tile("FD released", total([r for r in got if r["kind"] == "FD released"])), b.tile("Loans received", total([r for r in got if r["kind"] == "Loan received"]))]),
        b.table("Loan-wise repayment", [b.col("party", "Lender"), b.col("ref", "Loan no"), b.col("entries", "Payments", "count"), b.col("principal", "Principal", R),
                                        b.col("interest", "Interest", R), b.col("amount", "Total", R)], lenders,
                total={"party": "Total", **sums(lenders, ["entries", "principal", "interest", "amount"])}, note="Only repayments made from a bank account."),
        b.table("BG-wise charges", [b.col("ref", "BG no"), b.col("entries", "Charges", "count"), b.col("base", "Charge", R), b.col("gst", "GST", R), b.col("amount", "Total", R)],
                bgs, total={"ref": "Total", **sums(bgs, ["entries", "base", "gst", "amount"])}),
        b.table("FD, Individual TDS deposit and other bank movement", [b.col("kind", "Type"), b.col("side", "Paid / received"), b.col("entries", "Entries", "count"), b.col("amount", "Amount", R)],
                other),
    ])


def gst_return(d):
    """1M.3 the GST Return Sheet inside the CA's date range and rights."""
    import gst_return_sheet
    return gst_return_sheet.section(gst_return_sheet.desk_data(d))


REPORTS = (summary, gst_register, gst_balance, tds_balance, tax_credit, gst_return, party_payments, expenses, salary, govt, bank, loans)
KINDS = {"date": "date", "text": "text", "money": R}


def entry_sections(d):
    """The In Audit entries of every section, for the Excel copy."""
    out = []
    for key in USED:
        rows = d.rows[key]
        cols = [b.col(c[0], c[1], KINDS[c[2]]) for c in COLUMNS[key]]
        totals = {c["key"]: total(rows, c["key"]) for c in cols if c["kind"] == R}
        section = b.section(f"entries_{key}", f"Entries · {TITLES[key]}"[:60], "", [b.table(TITLES[key], cols, rows, total={cols[0]["key"]: "", **totals})])
        section["segment"] = "Entries"
        out.append(section)
    return out


async def build(user, start, end, site_ids=None, with_entries=False):
    d = await Desk(user, start, end, site_ids).load()
    sections = []
    for make in REPORTS:
        section = make(d)
        section["blocks"] = [x for x in section["blocks"] if b.filled(x)]
        section["segment"] = SEGMENTS[section["key"]]
        sections.append(section)
    if with_entries:
        sections += entry_sections(d)
    chosen = [d.site_names.get(i, "?") for i in (site_ids or [])]
    now = datetime.now(IST)
    meta = {"title": "CA Master Book", "company": d.own["legal_name"] or d.firm, "address": " · ".join(x for x in (d.own["gstin"] and f"GSTIN {d.own['gstin']}", d.own["state"]) if x),
            "scope": ", ".join(chosen[:3]) + (f" +{len(chosen) - 3} more" if len(chosen) > 3 else "") if chosen else "All sites",
            "period": {"from": start, "to": end, "text": period_text((start, end))}, "as_of": end, "as_of_text": day_text(end), "compare": None, "unit": "exact",
            "generated_at": now.strftime("%d %b %Y, %I:%M %p"), "generated_by": user.get("name") or "",
            "ref": hashlib.sha256(f"{d.cid}|{start}|{end}|{site_ids}|{now.isoformat()}".encode()).hexdigest()[:10].upper(),
            "checks": {"passed": 1, "total": 1} if d.bank_tie else None, "failed": [], "gstin": d.own["gstin"], "bank_matches": d.bank_tie}
    return {"meta": meta, "sections": sections}
