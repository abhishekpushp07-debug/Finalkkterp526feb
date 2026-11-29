"""One-click Tally file of the In Audit entries: ledger masters + vouchers in Tally's own import XML.

Safety rules: every voucher is checked to add up to zero before it is written; each voucher carries a fixed id, so the same
entry is always the same voucher; nothing is altered or deleted in Tally (ACTION is always Create); an entry that cannot be
posted with certainty is not guessed, it is listed under "Not sent to Tally" with the reason."""
import io
import re
import zipfile
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from xml.sax.saxutils import escape

from fastapi import HTTPException

from audit_book import BANK, CASH, KEYS, SECTIONS, WALLET, Book, need
from deps import db, create_audit_log
from supplier_settlement import money

from . import tax
from .reports import BILL_FIELDS

USED = [k for k in KEYS if k != "pc"]
TITLES = {s[0]: s[1] for s in SECTIONS}
GROUPS = ("Sundry Creditors", "Sundry Debtors", "Bank Accounts", "Cash-in-Hand", "Purchase Accounts", "Direct Expenses", "Indirect Expenses", "Indirect Incomes",
          "Duties & Taxes", "Loans (Liability)", "Secured Loans", "Unsecured Loans", "Loans & Advances (Asset)", "Deposits (Asset)", "Current Assets",
          "Current Liabilities", "Investments", "Suspense A/c")
# key -> (name in Tally, group). "Cash" is a ledger every Tally company already has.
FIXED = {
    "cash": ("Cash", "Cash-in-Hand"), "input_cgst": ("Input CGST", "Duties & Taxes"), "input_sgst": ("Input SGST", "Duties & Taxes"),
    "input_igst": ("Input IGST", "Duties & Taxes"), "round_off": ("Round Off", "Indirect Expenses"), "tds_payable": ("TDS Payable", "Duties & Taxes"),
    "salary": ("Salary", "Indirect Expenses"), "staff_advance": ("Staff Advance", "Loans & Advances (Asset)"), "loan_interest": ("Interest on Loan", "Indirect Expenses"),
    "loan_unknown": ("Loan (lender not named)", "Loans (Liability)"), "bg_charges": ("Bank Guarantee Charges", "Indirect Expenses"),
    "bg_gst": ("Input GST on Bank Charges", "Duties & Taxes"), "fd": ("Fixed Deposits", "Deposits (Asset)"), "fd_interest": ("Interest on Fixed Deposit", "Indirect Incomes"),
    "tds_receivable": ("TDS Receivable", "Current Assets"), "gst_tds_receivable": ("GST TDS Receivable", "Current Assets"),
    "retention_receivable": ("Retention Money with Department", "Current Assets"), "other_deduction": ("Deductions by Department", "Indirect Expenses"),
    "other_income": ("Other Income", "Indirect Incomes"),
}
COMPONENT = {"tds": "tds_receivable", "gst": "gst_tds_receivable", "retention": "retention_receivable", "other": "other_deduction"}
NOTES = [
    "First try the file in a copy (backup) of the Tally company. Import the masters file first, then the vouchers file.",
    "Cash and wallet payments are credited to the Cash ledger. Cash drawn from the bank is not an Audit entry, so enter that in Tally yourself.",
    "Govt receipts are credited to a Department ledger (Sundry Debtors), one per site. Sales / RA bills are not entered in SitePe.",
    "Importing the same file twice makes the same vouchers again in Tally unless 'overwrite voucher with same GUID' is on. Import each period once.",
    "Payment + Individual TDS / Only Individual TDS: the Individual TDS part is its own voucher (party debit, bank credit, challan no. in the narration); it was cut and deposited the same day, so TDS Payable is not used.",
    "Salary TDS deposit: the Salary ledger is debited and the bank credited (challan reference and salary month in the narration). Net pay and this deposit together make the "
    "Gross salary. A cancelled deposit comes as its own Receipt voucher (bank debit, Salary credit).",
]
BAD = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def paise(value):
    return int((Decimal(str(value or 0)) * 100).to_integral_value())


def text(value, limit=200):
    return BAD.sub("", re.sub(r"\s+", " ", str(value or "")).strip())[:limit]


class Skip(Exception):
    pass


class Maker:
    def __init__(self, user, start, end, site_ids=None):
        need(user, "view")
        self.book, self.cid = Book(user, start, end, site_ids), user["company_id"]
        self.start, self.end = start, end
        self.ledgers, self.vouchers, self.skipped = {}, [], []

    # ── ledgers ───────────────────────────────────────────────────────────────

    def ledger(self, key, source=None, name=None, group=None):
        row = self.ledgers.get(key)
        if not row:
            default, default_group = FIXED.get(key) or (text(name, 90) or "Not named", group)
            kept = self.saved.get(key) or {}
            row = self.ledgers[key] = {"key": key, "source": source or default, "default": default, "name": text(kept.get("name"), 90) or default,
                                       "group": kept.get("group") if kept.get("group") in GROUPS else default_group, "uses": 0}
        row["uses"] += 1
        return key

    def party(self, row):
        party = self.parties.get(row.get("party_id"))
        if not party:
            raise Skip("No party on the entry")
        return self.ledger(f"party:{party['id']}", f"Party: {party.get('name')}", party.get("name"), "Sundry Creditors")

    def money_side(self, row, cash_ok=True):
        account = self.accounts.get(row.get("bank_id"))
        if row["mode"] == BANK and account:
            name = " - ".join(x for x in (account.get("bank_name"), (account.get("account_no") or "")[-4:]) if x)
            return self.ledger(f"bank:{account['id']}", f"Bank: {name}", name, "Bank Accounts")
        if cash_ok and row["mode"] in (CASH, WALLET):
            return self.ledger("cash")
        raise Skip("No bank account on the entry")

    def loan(self, row):
        loan = self.loans.get(row.get("loan_id"))
        if not loan:
            return self.ledger("loan_unknown")
        name = " - ".join(x for x in (loan.get("lender_name"), loan.get("loan_no")) if x)
        return self.ledger(f"loan:{loan['id']}", f"Loan: {name}", name, "Loans (Liability)")

    # ── one voucher per entry: [(ledger key, +debit / -credit)] ───────────────

    def pairs(self, head, row):
        amount = row["amount"]
        if head == "challans":
            raise Skip("Challan: the bill is not made yet")
        if head == "p2":
            raise Skip("P2: there is no bank account on the deal")
        if head == "bills":
            return self.purchase(row)
        if head in ("supplier", "subcontractor", "labour"):
            return [(self.party(row), amount), (self.money_side(row), -amount)]
        if head == "salary":
            return [(self.ledger("staff_advance" if row["kind"] == "Staff advance" else "salary"), amount), (self.money_side(row, cash_ok=False), -amount)]
        if head == "expenses":
            kind = text(row["kind"], 60) or "Other"
            return [(self.ledger(f"expense:{kind.lower()}", f"Expense category: {kind}", kind, "Indirect Expenses"), amount), (self.money_side(row), -amount)]
        if head == "loan":
            principal, interest = row.get("principal") or 0, row.get("interest") or 0
            if paise(principal) + paise(interest) != paise(amount):
                principal, interest = amount, 0
            return [(self.loan(row), principal), (self.ledger("loan_interest"), interest), (self.money_side(row, cash_ok=False), -amount)]
        if head == "bg":
            return [(self.ledger("bg_charges"), row.get("base") or 0), (self.ledger("bg_gst"), row.get("gst") or 0), (self.money_side(row, cash_ok=False), -amount)]
        if head == "other_out" and row.get("from_payment"):   # TDS of a payment: cut and deposited the same day, so it settles the party directly
            return [(self.party(row), amount), (self.money_side(row, cash_ok=False), -amount)]
        if head == "other_out" and row["kind"].startswith("Salary TDS"):   # the salary cost is the slip's Gross: the net pay and this deposit together make it
            return [(self.ledger("salary"), amount), (self.money_side(row, cash_ok=False), -amount)]
        if head == "other_out":
            return [(self.ledger("fd" if row["kind"] == "FD placed" else "tds_payable"), amount), (self.money_side(row, cash_ok=False), -amount)]
        if head == "govt":
            return self.receipt(row)
        return self.other_receipt(row)

    def purchase(self, row):
        doc = self.bills.get(row["id"]) or {}
        if row["amount"] <= 0:
            raise Skip("Purchase adjustment (credit / debit note): enter it by hand")
        party_key = self.party(row)
        state = tax.state_of((self.parties.get(row["party_id"]) or {}).get("gstin"))
        parts = tax.split(row["gst"], self.own_state, state and state[0])
        if parts["unsplit"]:
            raise Skip("GST cannot be split: the company GSTIN or the party GSTIN is missing")
        lines, round_off = tax.rate_lines(doc) if doc else ([(None, row["taxable"], row["gst"])], 0.0)
        out = []
        for rate, base, _ in lines:
            name = "Purchase (GST rate not given)" if rate is None else "Purchase (No GST)" if not rate else f"Purchase @ {rate:g}% GST"
            out.append((self.ledger(f"purchase:{'x' if rate is None else f'{rate:g}'}", name, name, "Purchase Accounts"), base))
        out += [(self.ledger(f"input_{k}"), parts[k]) for k in ("cgst", "sgst", "igst") if parts[k]]
        held = money(doc.get("withholding_amount") or 0)
        out += [(party_key, -money(row["amount"] - held))] + ([(self.ledger("tds_payable"), -held)] if held else [])
        gap = -sum(paise(v) for _, v in out) / 100
        if abs(gap - round_off) > 0.05:
            raise Skip("The bill's parts do not add up to its total")
        return out + ([(self.ledger("round_off"), gap)] if gap else [])

    def receipt(self, row):
        bank = self.money_side(row, cash_ok=False)
        debtor = self.ledger(f"govt:{row.get('site_id') or 'none'}", f"Govt receipts of site: {self.sites.get(row.get('site_id'), 'no site')}",
                             f"{self.sites.get(row.get('site_id')) or 'Govt'} - Department", "Sundry Debtors")
        if row["kind"] != "Receipt":
            part = COMPONENT.get((self.receipts.get(row["id"]) or {}).get("component"))
            if not part:
                raise Skip("Later collection without a deduction type")
            return [(bank, row["amount"]), (self.ledger(part), -row["amount"])]
        cut = [(self.ledger(COMPONENT[k]), row.get(k) or 0) for k in ("tds", "gst", "retention", "other")]
        if paise(row["amount"]) + sum(paise(v) for _, v in cut) != paise(row.get("gross") or 0):
            raise Skip("Receipt figures do not add up (gross less deductions is not the net received)")
        return [(bank, row["amount"]), *cut, (debtor, -(row.get("gross") or 0))]

    def other_receipt(self, row):
        bank, amount = self.money_side(row, cash_ok=False), row["amount"]
        if row["kind"] == "Loan received":
            return [(bank, amount), (self.loan(row), -amount)]
        if row["kind"] == "FD released":
            move = self.fd_moves.get(row["id"]) or {}
            principal, interest = move.get("principal_returned") or 0, move.get("interest_received") or 0
            if paise(principal) + paise(interest) != paise(amount):
                principal, interest = amount, 0
            return [(bank, amount), (self.ledger("fd"), -principal), (self.ledger("fd_interest"), -interest)]
        return [(bank, amount), (self.ledger("other_income"), -amount)]

    # ── build ─────────────────────────────────────────────────────────────────

    async def load(self):
        book, cid = self.book, self.cid
        data = await book.rows(USED)
        rows = {key: [r for r in group if r["audit"]] for key, group in data.items()}
        every = [r for group in rows.values() for r in group]
        ids = lambda field, group=every: list({r[field] for r in group if r.get(field)})  # noqa: E731
        find = lambda coll, wanted, fields: db[coll].find({"company_id": cid, "id": {"$in": wanted}}, {"_id": 0, "id": 1, **fields}).to_list(None)  # noqa: E731
        self.accounts = (await book.bank())["accounts"]
        self.parties = {x["id"]: x for x in await find("parties", ids("party_id"), {"name": 1, "gstin": 1})}
        self.loans = {x["id"]: x for x in await find("loans_v2", ids("loan_id"), {"lender_name": 1, "loan_no": 1})}
        self.bills = {x["id"]: x for x in await db.bills.find({"company_id": cid, "id": {"$in": ids("id", rows["bills"])}}, BILL_FIELDS).to_list(None)}
        self.receipts = {x["id"]: x for x in await find("govt_receipts", ids("id", rows["govt"]), {"component": 1})}
        self.fd_moves = {x["id"]: x for x in await find("fd_cash_movements", ids("id", rows["received"]), {"principal_returned": 1, "interest_received": 1})}
        self.sites = {s["id"]: s.get("name") or "" async for s in db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1})}
        self.saved = {x["key"]: x async for x in db.ca_tally_ledgers.find({"company_id": cid}, {"_id": 0})}
        self.own_state = (tax.state_of((await tax.settings(cid))["gstin"]) or (None, None))[0]
        for head in USED:
            for row in sorted(rows[head], key=lambda r: (r["date"], r["ref"] or "", r["id"] or "")):
                self.add(head, row)
        used = Counter(key for v in self.vouchers for key, _ in v["pairs"])   # a ledger is listed only when a voucher really uses it
        self.ledgers = {key: {**row, "uses": used[key]} for key, row in self.ledgers.items() if used[key]}
        return self

    def add(self, head, row):
        party = (self.parties.get(row.get("party_id")) or {}).get("name") or row.get("name") or ""
        try:
            if not paise(row["amount"]):
                raise Skip("Zero amount")
            pairs = [(key, money(value)) for key, value in self.pairs(head, row) if paise(value)]
            if sum(paise(v) for _, v in pairs) or len(pairs) < 2:
                raise Skip("The entry does not add up to zero")
        except Skip as why:
            self.skipped.append({"section": TITLES[head], "date": row["date"], "ref": row["ref"] or "", "party": party, "amount": row["amount"], "reason": str(why)})
            return
        cash = sum(paise(v) for key, v in pairs if key == "cash" or key.startswith("bank:"))
        kind = "Purchase" if head == "bills" else "Payment" if cash < 0 else "Receipt"
        pairs.sort(key=lambda p: p[1] < 0 if kind == "Payment" else p[1] > 0)   # Payment: debit lines first; Receipt and Purchase: credit lines first
        doc = self.bills.get(row["id"]) or {}
        words = " | ".join(x for x in (f"SitePe {TITLES[head]}", row["ref"], party, row.get("ra_bill") and f"RA bill {row['ra_bill']}", row["kind"], row["detail"]) if x)
        self.vouchers.append({"id": f"sitepe-{self.cid}-{head}-{row['id']}", "type": kind, "date": row["date"], "number": text(row["ref"], 40),
                              "reference": text(doc.get("supplier_invoice_no"), 40), "narration": text(words, 240), "pairs": pairs,
                              "party": next((key for key, _ in pairs if key.startswith(("party:", "govt:"))), None), "amount": abs(row["amount"])})

    def problems(self):
        seen, out = {}, []
        for row in self.ledgers.values():
            other = seen.setdefault(row["name"].lower(), row)
            if other is not row:
                out.append(f"Two ledgers have the same Tally name “{row['name']}”: {other['source']} and {row['source']}. Give one of them another name.")
        return out

    def preview(self):
        kinds, reasons = {}, {}
        for v in self.vouchers:
            k = kinds.setdefault(v["type"], [0, 0.0])
            k[0], k[1] = k[0] + 1, k[1] + v["amount"]
        for s in self.skipped:
            r = reasons.setdefault(s["reason"], [0, 0.0])
            r[0], r[1] = r[0] + 1, r[1] + s["amount"]
        debit = sum(paise(v) for x in self.vouchers for _, v in x["pairs"] if v > 0) / 100
        credit = -sum(paise(v) for x in self.vouchers for _, v in x["pairs"] if v < 0) / 100
        return {"filters": {"date_from": self.start, "date_to": self.end}, "counts": {"vouchers": len(self.vouchers), "ledgers": len(self.ledgers), "skipped": len(self.skipped)},
                "by_type": [{"type": k, "count": n, "amount": money(a)} for k, (n, a) in sorted(kinds.items())],
                "ledgers": sorted(self.ledgers.values(), key=lambda x: (GROUPS.index(x["group"]) if x["group"] in GROUPS else 99, x["name"].lower())),
                "skipped": self.skipped[:500], "skipped_by_reason": [{"reason": k, "count": n, "amount": money(a)} for k, (n, a) in sorted(reasons.items(), key=lambda x: -x[1][0])],
                "debit": money(debit), "credit": money(credit), "balanced": paise(debit) == paise(credit), "problems": self.problems(), "notes": NOTES, "groups": list(GROUPS)}

    # ── XML ───────────────────────────────────────────────────────────────────

    def name(self, key):
        return escape(self.ledgers[key]["name"], {'"': "&quot;"})

    def masters_xml(self):
        body = "".join(
            f'<TALLYMESSAGE xmlns:UDF="TallyUDF"><LEDGER NAME="{self.name(row["key"])}" ACTION="Create"><NAME.LIST><NAME>{self.name(row["key"])}</NAME></NAME.LIST>'
            f'<PARENT>{escape(row["group"])}</PARENT></LEDGER></TALLYMESSAGE>\n'
            for row in self.ledgers.values() if not (row["key"] == "cash" and row["name"] == "Cash"))
        return envelope("All Masters", body)

    def vouchers_xml(self):
        out = []
        for v in self.vouchers:
            entries = "".join(
                f'<ALLLEDGERENTRIES.LIST><LEDGERNAME>{self.name(key)}</LEDGERNAME><ISDEEMEDPOSITIVE>{"Yes" if value > 0 else "No"}</ISDEEMEDPOSITIVE>'
                f'<AMOUNT>{-value:.2f}</AMOUNT></ALLLEDGERENTRIES.LIST>' for key, value in v["pairs"])   # Tally: debit is negative, credit is positive
            out.append(
                f'<TALLYMESSAGE xmlns:UDF="TallyUDF"><VOUCHER REMOTEID="{escape(v["id"])}" VCHTYPE="{v["type"]}" ACTION="Create" OBJVIEW="Accounting Voucher View">'
                f'<DATE>{v["date"].replace("-", "")}</DATE><GUID>{escape(v["id"])}</GUID><VOUCHERTYPENAME>{v["type"]}</VOUCHERTYPENAME>'
                + (f'<VOUCHERNUMBER>{escape(v["number"])}</VOUCHERNUMBER>' if v["number"] else "") + (f'<REFERENCE>{escape(v["reference"])}</REFERENCE>' if v["reference"] else "")
                + (f'<PARTYLEDGERNAME>{self.name(v["party"])}</PARTYLEDGERNAME>' if v["party"] else "")
                + f'<PERSISTEDVIEW>Accounting Voucher View</PERSISTEDVIEW><ISINVOICE>No</ISINVOICE><NARRATION>{escape(v["narration"])}</NARRATION>{entries}</VOUCHER></TALLYMESSAGE>\n')
        return envelope("Vouchers", "".join(out))

    def read_me(self, firm):
        view = self.preview()
        lines = [f"SitePe to Tally · {firm}", f"Period {self.start} to {self.end}", "",
                 f"Vouchers in this file: {view['counts']['vouchers']} (debit {view['debit']:.2f} = credit {view['credit']:.2f})",
                 *[f"  {x['type']}: {x['count']} vouchers, {x['amount']:.2f}" for x in view["by_type"]],
                 f"Ledgers used: {view['counts']['ledgers']}", f"Entries NOT in this file: {view['counts']['skipped']}",
                 *[f"  {x['count']} x {x['reason']} ({x['amount']:.2f})" for x in view["skipped_by_reason"]], "", "HOW TO IMPORT",
                 "1. Take a backup of the Tally company, or open a copy of it.",
                 "2. TallyPrime: Alt+O (Import) > Masters > choose 1_Tally_Masters.xml. Existing ledgers with the same name are kept.",
                 "3. TallyPrime: Alt+O (Import) > Transactions > choose 2_Tally_Vouchers.xml.",
                 "   (Tally ERP 9: Gateway of Tally > Import of Data > Masters, then Vouchers.)",
                 "4. Check the Day Book for the period against the SitePe CA Master Book.", "", "NOTES", *[f"- {n}" for n in NOTES]]
        return "\r\n".join(lines)


def envelope(report, body):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<ENVELOPE><HEADER><TALLYREQUEST>Import Data</TALLYREQUEST></HEADER><BODY><IMPORTDATA>'
            f'<REQUESTDESC><REPORTNAME>{report}</REPORTNAME></REQUESTDESC><REQUESTDATA>\n{body}</REQUESTDATA></IMPORTDATA></BODY></ENVELOPE>\n')


async def preview(user, start, end, site_ids=None):
    return (await Maker(user, start, end, site_ids).load()).preview()


async def package(user, start, end, site_ids=None):
    """(zip bytes, file name): masters, vouchers and a read-me. Refused while two ledgers share a name."""
    need(user, "export")
    maker = await Maker(user, start, end, site_ids).load()
    if maker.problems():
        raise HTTPException(409, maker.problems()[0])
    if not maker.vouchers:
        raise HTTPException(409, "There is no entry to send to Tally in this period")
    firm = (await db.companies.find_one({"id": maker.cid}, {"_id": 0, "name": 1}) or {}).get("name") or ""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as box:
        box.writestr("0_Read_me_first.txt", maker.read_me(firm))
        box.writestr("1_Tally_Masters.xml", maker.masters_xml())
        box.writestr("2_Tally_Vouchers.xml", maker.vouchers_xml())
    await create_audit_log(maker.cid, "audit_book", "tally", "export", user["id"], user.get("name", ""),
                           after_data={"date_from": start, "date_to": end, "vouchers": len(maker.vouchers), "ledgers": len(maker.ledgers)})
    return out.getvalue(), f"SitePe_Tally_{start}_to_{end}.zip"


async def save_names(user, rows):
    """The Owner / CA writes the exact ledger name and group used in their Tally, so no second ledger is made there."""
    now = datetime.now(timezone.utc).isoformat()
    for row in rows[:2000]:
        name, group = text(row.name, 90), row.group if row.group in GROUPS else None
        if not row.key or len(row.key) > 160:
            continue
        if not name and not group:
            await db.ca_tally_ledgers.update_one({"company_id": user["company_id"], "key": row.key}, {"$set": {"name": "", "group": None, "updated_at": now}})
            continue
        await db.ca_tally_ledgers.update_one({"company_id": user["company_id"], "key": row.key}, {"$set": {
            "id": f"{user['company_id']}:{row.key}", "name": name, "group": group, "updated_by": user["id"], "updated_at": now}}, upsert=True)
    await create_audit_log(user["company_id"], "audit_book", "tally_ledgers", "update", user["id"], user.get("name", ""), after_data={"ledgers": len(rows)})
    return {"message": "Tally names saved"}
