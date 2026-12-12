"""One-click Tally file of the In Audit entries: ledger masters + vouchers in Tally's own import XML.

Safety rules: every voucher is checked to add up to zero before it is written; each voucher carries a fixed id, so the same
entry is always the same voucher; nothing is altered or deleted in Tally (ACTION is always Create); an entry that cannot be
posted with certainty is not guessed, it is listed under "Not sent to Tally" with the reason."""
import re
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from xml.sax.saxutils import escape

from fastapi import HTTPException

from audit_book import BANK, CASH, KEYS, SECTIONS, WALLET, Book, need
from deps import db, create_audit_log
from feature_flags import flag_state
from profit_rules import held_rule
from supplier_settlement import money
from tax_office import HEADS as TAX_HEADS, REFUND_SOURCE, office_id

from . import tax
from . import tally_list as tl
from . import tally_register as tr
from . import tally_settings as ts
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
    "retention_receivable": ("Security Deposit / Retention with Department", "Current Assets"), "other_deduction": ("Deductions by Department", "Indirect Expenses"),
    "security_receivable": ("Security Deposit with Department", "Current Assets"),   # R-BUG-150: a receipt's retention marked Security Deposit
    "other_income": ("Other Income", "Indirect Incomes"),
    "gst_cash": ("GST Electronic Cash Ledger", "Current Assets"), "labour_cess": ("Labour Cess", "Direct Expenses"),
    "royalty": ("Royalty / Seigniorage", "Direct Expenses"), "penalty": ("Penalty / Time Extension", "Indirect Expenses"),
    "te_held": ("Time Extension Held by Department", "Current Assets"), "penalty_refund": ("Penalty / Time Extension Refund", "Indirect Incomes"),
    "deposit:emd": ("EMD Deposits", "Deposits (Asset)"), "deposit:security": ("Security Deposits Given", "Deposits (Asset)"),
    "deposit:rent_deposit": ("Rent Deposits Given", "Deposits (Asset)"), "deposit:other": ("Other Deposits Given", "Deposits (Asset)"),
    "deposit_forfeited": ("EMD / Security Forfeited", "Indirect Expenses"),
}
DEPOSIT_SHORT = {"emd": "EMD", "security": "Security Deposit", "rent_deposit": "Rent Deposit", "other": "Deposit"}
COMPONENT = {"tds": "tds_receivable", "gst": "gst_tds_receivable", "retention": "retention_receivable", "other": "other_deduction", "time_extension": "te_held"}
NOTES = [
    "First try the file in a copy (backup) of the Tally company. Import the masters file first, then the vouchers file.",
    "Cash and wallet payments are credited to the Cash ledger. Cash drawn from the bank is not an Audit entry, so enter that in Tally yourself.",
    "Govt receipts are credited to a Department ledger (Sundry Debtors), one per site. Sales / RA bills are not entered in SitePe.",
    "Importing the same file twice makes the same vouchers again in Tally unless 'overwrite voucher with same GUID' is on. Import each period once.",
    "Payment + Individual TDS / Only Individual TDS: the Individual TDS part is its own voucher (party debit, bank credit, challan no. in the narration); it was cut and deposited the same day, so TDS Payable is not used.",
    "Salary TDS: on the day the slip's salary is first paid a Journal 'Salary Dr / TDS Payable Cr' (the TDS cut from the slip; an unpaid slip has none yet); net pay is Salary Dr / Bank Cr; "
    "the deposit is TDS Payable Dr / Bank Cr (challan reference and salary month in the narration). Salary = Gross, TDS Payable = TDS still to deposit. "
    "A cancelled deposit comes as its own Receipt voucher (bank debit, TDS Payable credit).",
    "Tax jama aur refund: Income Tax payment -> 'Advance Tax / Income Tax Paid FY ..' (us FY ka), GST payment -> 'GST Electronic Cash Ledger'; refund ulta (bank debit). "
    "Govt receipt: Labour Cess, Royalty / Seigniorage, Penalty / Time Extension apne ledger me; baaki katauti 'Deductions by Department'. Jo voucher pehle Tally me ja chuke, wo waise hi rahenge.",
    "Jama (EMD / Security / Kiraya) diya: 'EMD Deposits' / 'Security Deposits Given' (asset) debit; wapas aaya to wahi ledger credit; zabt hua to "
    "'EMD / Security Forfeited' debit (Journal). Settings me 'har department ka alag jama ledger' chalu karne par har party ka apna jama ledger banta hai.",
]
BAD = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def paise(value):
    return int((Decimal(str(value or 0)) * 100).to_integral_value())


def fy_of(day):
    first = int(day[:4]) - (day[5:7] < "04")
    return f"{first}-{(first + 1) % 100:02d}"


def text(value, limit=200):
    return BAD.sub("", re.sub(r"\s+", " ", str(value or "")).strip())[:limit]


def site_shares(total, costs):
    """Paise of a multi-site salary slip split by its site allocation (largest remainder, like payroll); None = one site only."""
    from decimal import ROUND_FLOOR, Decimal
    rows = [(c["site_id"], Decimal(str(c.get("allocation_pct") or 0))) for c in costs or [] if c.get("site_id")]
    weight = sum(p for _, p in rows)
    if len(rows) < 2 or weight <= 0:
        return None
    if total < 0:   # a reversal mirrors its payment's split exactly
        return [(sid, -x) for sid, x in site_shares(-total, costs)]
    # R-BUG-197: the payroll's own largest-remainder rule (payment_sources.allocate_salary_cost), so site figures match to the paisa
    exact = [Decimal(total) * p / weight for _, p in rows]
    floors = [int(x.to_integral_value(rounding=ROUND_FLOOR)) for x in exact]
    for i in sorted(range(len(rows)), key=lambda i: (-(exact[i] - floors[i]), rows[i][0]))[:total - sum(floors)]:
        floors[i] += 1
    return [(sid, x) for (sid, _), x in zip(rows, floors) if x]


class Skip(Exception):
    pass


def is_held(doc):
    return doc.get("time_extension_basis") == "held" and held_rule()


def banked(p):
    """In Audit like the Salary section: paid from a bank account (a cash or wallet salary payment is outside Audit)."""
    return bool(p.get("bank_account_id")) and not p.get("is_cash") and p.get("payment_mode") != "cash" and p.get("source_module") != "wallet_spend"


async def sent_batches(cid):
    """The Tally files already given to the CA (open / confirming / imported): their period, sites and when each was made."""
    return await db.ca_tally_batches.find({"company_id": cid, "state": {"$in": ["open", "confirming", "imported"]}},
                                          {"_id": 0, "id": 1, "date_from": 1, "date_to": 1, "site_ids": 1, "created_at": 1}).to_list(None)


async def sent_journals(cid, batches):
    """R-BUG-269: {Salary TDS Journal entry id: when it first went to the CA} from the Tally register (only files really given)."""
    made = {b.get("id"): str(b.get("created_at") or "") for b in batches}
    out = {}
    async for r in db.ca_tally_register.find({"company_id": cid, "kind": "entry", "entry_key": {"$regex": f"^{re.escape(f'sitepe-{cid}-salary-tdscut-')}"}},
                                             {"_id": 0, "entry_id": 1, "batch_id": 1, "batches": 1}):
        times = [made[b] for b in {r.get("batch_id"), *(r.get("batches") or [])} if b in made]
        if times:
            out[r["entry_id"]] = min(times + ([out[r["entry_id"]]] if r["entry_id"] in out else []))
    return out


def lanes_of(s):
    """R-BUG-257: one lane per site share of a multi-site slip (each share is its own Journal with its own 'sent'), else one lane."""
    rows = [c for c in s.get("site_costs") or [] if c.get("site_id")]
    if len(rows) >= 2 and sum(Decimal(str(c.get("allocation_pct") or 0)) for c in rows) > 0:   # the same test as site_shares
        return [(f"-{c['site_id']}", {c["site_id"]}) for c in rows if Decimal(str(c.get("allocation_pct") or 0)) > 0]
    return [("", {s["site_id"]} if s.get("site_id") else set())]


def sent_before(batches, day, moment, sites):
    """Pocket 3 (R-BUG-213/229): was a file holding this day, for one of these sites, already with the CA at that moment? (that month's own
    batch, never the whole company's latest; decided by when things were entered, so a later read never moves a Journal)"""
    return any(b["date_from"] <= day <= b["date_to"] and str(b.get("created_at") or "") < str(moment or "")
               and (not b.get("site_ids") or not sites or set(b["site_ids"]) & sites) for b in batches)


async def tds_events(cid, start, end):
    """Plan 10 Dec, Section 192 (TDS is cut on the actual payment): each slip's Salary TDS follows its In Audit (bank) payouts in the order they
    were entered. The first live payout books it on its own day; a later-entered payout dated earlier never moves it. When the booked payout is
    reversed: an opposite Journal on the reversal day, and if another live payout remains, a new Journal on that payout's day (on the reversal
    day when that payout's own batch was already with the CA). With no live payout left, the next one books it again the same way.
    Pocket 3: a TDS change after the booked Journal went to the CA = an opposite Journal of the old amount and a new one of the new amount on
    the change day (the sent Journal never changes); before it went, the Journal simply carries the new amount.
    Returns ({slip: [(day, +1 / -1, n, amount)]}, {slip: day of its first cash payout when no Journal falls in the period},
             {slip: cash paid in the period when a bank Journal also falls in it})."""
    from rejected_rule import counting, counts
    base = counting({"company_id": cid, "slip_id": {"$nin": [None, ""]}})
    slips = set(await db.salary_payments.distinct("slip_id", {**base, "payment_date": {"$gte": start, "$lte": end}}))
    slips |= set(await db.salary_slips.distinct("id", {"company_id": cid, "tds_changes.day": {"$gte": start, "$lte": end}}))
    if not slips:
        return {}, {}, {}
    import salary_tds
    docs = {s["id"]: s async for s in db.salary_slips.find({"company_id": cid, "id": {"$in": list(slips)}},
                                                            {**salary_tds.SLIP_FIELDS, "site_costs": 1, "tds_changes": 1})}
    pays = await db.salary_payments.find({**base, "slip_id": {"$in": list(slips)}}, {"_id": 0, "id": 1, "slip_id": 1, "payment_date": 1, "amount": 1,
                                                                                    "created_at": 1, "reverses_salary_payment_id": 1, "source_payment_id": 1,
                                                                                    "bank_account_id": 1, "payment_mode": 1}).to_list(None)
    mains = {m["id"]: m for m in await db.payments.find({"company_id": cid, "id": {"$in": [x["source_payment_id"] for x in pays if x.get("source_payment_id")]}},
                                                        {"_id": 0, "id": 1, "bank_account_id": 1, "is_cash": 1, "source_module": 1}).to_list(None)}
    audit = {x["id"]: banked(mains.get(x.get("source_payment_id")) or x) for x in pays}
    batches = await sent_batches(cid)
    journals = await sent_journals(cid, batches)
    walk = {}
    for x in pays:   # the slip's history in the order it was entered: payouts, reversals and TDS changes
        walk.setdefault(x["slip_id"], []).append((str(x.get("created_at") or x["payment_date"]), x["payment_date"], x["id"], x))
    for sid, s in docs.items():
        for c in s.get("tds_changes") or []:
            walk.setdefault(sid, []).append((str(c.get("at") or ""), c.get("day") or "", f"tds-{c.get('at')}", {"change": c}))
    events, outside, part = {}, {}, {}
    for slip, rows in walk.items():
        s = docs.get(slip) or {}
        cash, lanes = {}, {}
        for rid, sites in lanes_of(s):   # R-BUG-257: each site share decides its own 'sent' (a file of site A never moves site B's Journal)
            out = walk_lane(rows, s, rid, sites, audit, batches, journals, slip, cash)
            if not counts(s):   # R-BUG-353: a cancelled / rejected slip keeps only what already went to the CA (a sent Journal and its opposite)
                out = sent_pairs(out, slip, rid, journals)
            if out:
                lanes[rid] = out
        if lanes:
            events[slip] = lanes
        cash = [(d, a) for d, a in cash.values() if start <= d <= end]
        mine = [e for out in lanes.values() for e in out]
        if cash and not any(start <= d <= end for d, *_ in mine):   # R-BUG-205: a cash payout whose TDS Journal is not in this period
            outside[slip] = min(d for d, _ in cash)
        elif cash:   # Pocket 3: bank and cash in the same period: the Journal is on the bank payout, the cash part is explained in Milaan
            part[slip] = money(sum(a for _, a in cash))
    return events, outside, part


def sent_pairs(out, slip, rid, journals):
    """A slip that no longer counts: each booked Journal stays only if it was in a file given to the CA, and then its opposite stays too."""
    keep, sent = [], False
    for e in out:
        if e[1] > 0:
            sent = f"tdscut-{slip}{f'-{e[2]}' if e[2] else ''}{rid}" in journals
            if sent:
                keep.append(e)
        elif sent:
            keep.append(e)
            sent = False
    return keep


def walk_lane(rows, s, rid, sites, audit, batches, journals, slip, cash):
    """One site share's Salary TDS Journals in the order things were entered: [(day, +1 / -1, n, amount)] (zero-amount ones dropped)."""
    import salary_tds
    changes = s.get("tds_changes") or []
    tds = money(changes[0].get("old") or 0) if changes else money(salary_tds.slip_tds(s) if s else 0)
    live, anchor, off, out, booked = {}, None, None, [], None   # booked = index in out of the live Journal

    def went(i, moment):   # R-BUG-269: this very Journal was in a file given to the CA before that moment
        n = out[i][2]
        at = journals.get(f"tdscut-{slip}{f'-{n}' if n else ''}{rid}")
        return bool(at) and at < str(moment or "")
    for moment, _, _, x in sorted(rows, key=lambda r: r[:3]):
        if "change" in x:
            c = x["change"]
            if booked is not None and money(c.get("new") or 0) != out[booked][3]:
                if went(booked, moment):   # with the CA already: opposite of the old, new of the new, on the change day
                    out.append((c["day"], -1, len(out), out[booked][3]))
                    out.append((c["day"], 1, len(out), money(c.get("new") or 0)))
                    booked = len(out) - 1
                elif not out[booked][3]:   # R-BUG-281: no Journal stood (TDS was 0 / removed): TDS added back is a new Journal on its own day
                    out[booked] = (c["day"], 1, out[booked][2], money(c.get("new") or 0))
                else:
                    out[booked] = (out[booked][0], 1, out[booked][2], money(c.get("new") or 0))
            tds = money(c.get("new") or 0)
            continue
        day = x["payment_date"]
        if money(x.get("amount") or 0) > 0:
            if not audit[x["id"]]:
                cash[x["id"]] = (day, money(x.get("amount") or 0))
                continue
            live[x["id"]] = day
            if anchor is None:
                anchor = x["id"]
                out.append((day if not off or not sent_before(batches, day, moment, sites) else max(day, off), 1, len(out), tds))
                booked = len(out) - 1
        elif x.get("reverses_salary_payment_id") in live:
            gone = x["reverses_salary_payment_id"]
            live.pop(gone)
            if gone != anchor:
                continue
            out.append((day, -1, len(out), out[booked][3]))
            anchor, off, booked = None, day, None
            if live:   # R-BUG-193: another live payout books it again, on its own day unless its own batch is already with the CA
                anchor, again = min(live.items(), key=lambda kv: (kv[1], kv[0]))
                out.append((again if not sent_before(batches, again, moment, sites) else day, 1, len(out), tds))
                booked = len(out) - 1
    return [e for e in out if e[3]]   # a zero-TDS Journal is no Journal


class Maker:
    def __init__(self, user, start, end, site_ids=None):
        need(user, "view")
        self.book, self.cid, self.user = Book(user, start, end, site_ids), user["company_id"], user
        self.start, self.end = start, end
        self.ledgers, self.vouchers, self.skipped = {}, [], []
        self.skip_reason, self.extra_types = {}, set()   # T4: why a sent entry cannot be posted now; reversal voucher types
        self.tds_outside = [0, 0.0]   # plan 10 Dec: slips with Salary TDS paid in the period only outside Audit (no Journal): count, amount
        self.tds_cash_part = [0, 0.0]   # Pocket 3: slips paid by bank AND cash in the period: count, cash paid (the Journal is on the bank payout)

    # ── ledgers ───────────────────────────────────────────────────────────────

    def ledger(self, key, source=None, name=None, group=None):
        row = self.ledgers.get(key)
        if not row:
            default, default_group = FIXED.get(key) or (text(name, 90) or "Not named", group)
            kept = self.saved.get(key) or {}
            row = self.ledgers[key] = {"key": key, "source": source or default, "default": default, "name": text(kept.get("name"), 90) or default,
                                       "group": kept.get("group") if kept.get("group") in self.groups() else default_group, "uses": 0}
        row["uses"] += 1
        return key

    def groups(self):
        """Tally's own groups plus any group of the CA's uploaded Tally list."""
        return list(GROUPS) + [g["name"] for g in (self.tally_list or {}).get("groups", []) if g["name"] not in GROUPS]

    def party(self, row):
        party = self.parties.get(row.get("party_id"))
        if not party:
            raise Skip("No party on the entry")
        return self.ledger(f"party:{party['id']}", f"Party: {party.get('name')}", party.get("name"), "Sundry Creditors")

    def deposit(self, row):
        """Pocket 6: the jama asset ledger, one per kind, or one per party when the CA has switched that on."""
        kind = row.get("deposit_kind") if row.get("deposit_kind") in DEPOSIT_SHORT else "other"
        party = self.parties.get(row.get("party_id"))
        if self.settings.get("deposit_per_party") and party:
            name = f"{DEPOSIT_SHORT[kind]} - {party.get('name')}"
            return self.ledger(f"deposit:{kind}:{party['id']}", f"Jama: {name}", name, "Deposits (Asset)")
        return self.ledger(f"deposit:{kind}")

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
        if row.get("tax_head"):
            return self.tax(head, row)
        if head == "bills":
            return self.purchase(row)
        if row.get("deposit_zabt"):   # pocket 6: the department kept the jama (Journal, no bank)
            return [(self.ledger("deposit_forfeited"), amount), (self.deposit(row), -amount)]
        if head in ("supplier", "subcontractor", "labour") and row.get("purpose") == "deposit":
            return [(self.deposit(row), amount), (self.money_side(row), -amount)]   # a jama given (or, minus, coming back) is an asset
        if head in ("supplier", "subcontractor", "labour"):
            return [(self.party(row), amount), (self.money_side(row), -amount)]
        if row.get("tds_cut"):   # pocket 7: Salary TDS cut from the slip; its deposit (other_out) later clears TDS Payable
            return [(self.ledger("salary"), amount), (self.ledger("tds_payable"), -amount)]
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
        if head == "other_out":
            return [(self.ledger("fd" if row["kind"] == "FD placed" else "tds_payable"), amount), (self.money_side(row, cash_ok=False), -amount)]
        if head == "govt":
            return self.receipt(row)
        return self.other_receipt(row)

    def tax(self, head, row):
        """A2: Income Tax -> Advance Tax / Income Tax Paid of its FY; GST -> GST Electronic Cash Ledger. A refund is the same ledger, the other way."""
        amount, bank = row["amount"], self.money_side(row, cash_ok=False)
        if row["tax_head"] == "gst":
            ledger = self.ledger("gst_cash")
        else:
            fy = row.get("tax_period") if head == "supplier" else row.get("refund_fy")
            fy = fy if re.fullmatch(r"\d{4}-\d{2}", fy or "") else fy_of(row["date"])
            ledger = self.ledger(f"it_paid:{fy}", f"Income Tax paid: FY {fy}", f"Advance Tax / Income Tax Paid FY {fy}", "Loans & Advances (Asset)")
        return [(ledger, amount), (bank, -amount)] if head == "supplier" else [(bank, amount), (ledger, -amount)]

    def tagged(self, head, row):
        """A2: a payment to a Tax Office, or an Income Tax / GST refund, is a tax entry (section 'TDS / Tax jama aur refund').
        Owner 9 Dec: a held Time Extension written off (zabt), or that write-off undone, is a Journal of the event amount."""
        if head == "govt":
            doc = self.receipts.get(row["id"]) or {}
            if doc.get("component") == "time_extension" and doc.get("event_kind") in ("writeoff", "writeoff_reversal"):
                return {**row, "te_zabt": True, "amount": money(doc.get("event_amount") or 0)}
        tax_head = (self.offices.get(row.get("party_id")) if head == "supplier"
                    else self.refunds.get(row.get("source")) if head == "received" and row["kind"] == "Other income" else None)
        return {**row, "tax_head": tax_head} if tax_head else row

    def held_part(self, row):
        """R-BUG-150: the money the department holds on a receipt (and its later return / reversal) goes to 'Security Deposit with Department'
        when the receipt says Security Deposit; else the old 'Security Deposit / Retention with Department'."""
        kind = (self.receipts.get(row["id"]) or {}).get("retention_kind") or (self.receipts.get(row.get("source_id")) or {}).get("retention_kind")
        return "security_receivable" if kind == "security" else "retention_receivable"

    def refund_part(self, source, chosen=None):
        """R-BUG-164: money back on 'other' goes to the part the maker chose (plan 10 Dec), or the one named part it can only be (cess / royalty /
        penalty), else 'Deductions by Department'."""
        if chosen:
            return {"labour_cess": "labour_cess", "royalty": "royalty", "penalty": "penalty_refund"}.get(chosen, "other_deduction")
        held = is_held(source)
        named = {k: p for k, p in (("labour_cess", paise(source.get("labour_cess"))), ("royalty", paise(source.get("seigniorage_fee"))),
                                   ("penalty_refund", 0 if held else paise(source.get("time_extension_charge")))) if p}
        rest = paise(source.get("other_deduction")) - sum(named.values()) - (paise(source.get("time_extension_charge")) if held else 0)
        return next(iter(named)) if len(named) == 1 and rest <= 0 else "other_deduction"

    def named(self, row):
        """A1: the named parts of a Govt receipt's other deduction, each to its own ledger (all in paise); [] = nothing named."""
        doc, sign = self.receipts.get(row["id"]) or {}, 1
        if row.get("record_type") == "receipt_reversal":   # a cancelled receipt reverses the named parts of its original
            doc, sign = self.receipts.get(row.get("source_id")) or {}, -1
        te = "te_held" if is_held(doc) else "penalty"   # owner 9 Dec: a held Time Extension is an asset, not a penalty
        parts = [(key, sign * paise(doc.get(field))) for key, field in (("labour_cess", "labour_cess"), ("royalty", "seigniorage_fee"), (te, "time_extension_charge"))]
        parts = [(key, p) for key, p in parts if p]
        named, other = sum(p for _, p in parts), paise(row.get("other"))
        return parts if parts and all((p > 0) == (other > 0) for _, p in parts) and abs(named) <= abs(other) else []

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
        if row.get("te_zabt"):   # owner 9 Dec: a held Time Extension that will never come back (Journal, no bank)
            if not held_rule():
                raise Skip("Time Extension rule is switched off: the penalty was already booked on the receipt")
            return [(self.ledger("penalty"), row["amount"]), (self.ledger("te_held"), -row["amount"])]
        bank = self.money_side(row, cash_ok=False)
        debtor = self.ledger(f"govt:{row.get('site_id') or 'none'}", f"Govt receipts of site: {self.sites.get(row.get('site_id'), 'no site')}",
                             f"{self.sites.get(row.get('site_id')) or 'Govt'} - Department", "Sundry Debtors")
        if row["kind"] != "Receipt":
            doc = self.receipts.get(row["id"]) or {}
            part = COMPONENT.get(doc.get("component"))
            if not part:
                raise Skip("Later collection without a deduction type")
            if part == "retention_receivable":
                part = self.held_part(row)
            elif part == "other_deduction":
                part = self.refund_part(self.receipts.get(row.get("source_id")) or {}, doc.get("other_part"))
            elif part == "te_held" and not held_rule():
                part = "penalty_refund"   # switch off: a Time Extension back is penalty money back
            return [(bank, row["amount"]), (self.ledger(part), -row["amount"])]
        named = self.named(row)
        cut = [(self.ledger(self.held_part(row) if k == "retention" else COMPONENT[k]), row.get(k) or 0) for k in ("tds", "gst", "retention")]
        cut += [(self.ledger(key), p / 100) for key, p in named] + [(self.ledger("other_deduction"), (paise(row.get("other")) - sum(p for _, p in named)) / 100)]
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
        self.outcome, self.not_audit = {}, {self.vid(key, r) for key, group in data.items() for r in group if not r["audit"]}
        self.income_outside = [r for r in data.get("received") or [] if not r["audit"] and r.get("kind") == "Other income"]
        every = [r for group in rows.values() for r in group]
        ids = lambda field, group=every: list({r[field] for r in group if r.get(field)})  # noqa: E731
        find = lambda coll, wanted, fields: db[coll].find({"company_id": cid, "id": {"$in": wanted}}, {"_id": 0, "id": 1, **fields}).to_list(None)  # noqa: E731
        self.accounts = (await book.bank())["accounts"]
        self.parties = {x["id"]: x for x in await find("parties", ids("party_id"), {"name": 1, "gstin": 1, "pan": 1})}
        self.loans = {x["id"]: x for x in await find("loans_v2", ids("loan_id"), {"lender_name": 1, "loan_no": 1})}
        self.bills = {x["id"]: x for x in await db.bills.find({"company_id": cid, "id": {"$in": ids("id", rows["bills"])}}, BILL_FIELDS).to_list(None)}
        self.receipts = {x["id"]: x for x in await find("govt_receipts", ids("id", rows["govt"]) + ids("source_id", rows["govt"]),
                                                         {"labour_cess": 1, "seigniorage_fee": 1, "time_extension_charge": 1, "time_extension_basis": 1, "other_deduction": 1,
                                                          "source_event_id": 1, "retention_kind": 1})}
        # a later collection / write-off mirror carries its deduction type and amount on its event
        events = {e["id"]: e for e in await find("govt_receipt_events", [d["source_event_id"] for d in self.receipts.values() if d.get("source_event_id")],
                                                 {"component": 1, "amount": 1, "kind": 1, "other_part": 1, "reverses_event_id": 1})}
        older = [e["reverses_event_id"] for e in events.values() if e.get("reverses_event_id") and not e.get("other_part")]
        if older:   # R-BUG-195: a reversal saved before it carried its part takes the part of the refund it reverses
            parts = {e["id"]: e.get("other_part") for e in await find("govt_receipt_events", older, {"other_part": 1})}
            for e in events.values():
                if not e.get("other_part") and parts.get(e.get("reverses_event_id")):
                    e["other_part"] = parts[e["reverses_event_id"]]
        for d in self.receipts.values():
            e = events.get(d.get("source_event_id")) or {}
            d.update(component=e.get("component"), event_amount=e.get("amount"), event_kind=e.get("kind"), other_part=e.get("other_part"))
        from rejected_rule import counting
        originals = [r["id"] for r in rows["govt"] if r.get("record_type") == "original"]
        self.cancelled = set(await db.govt_receipts.distinct("source_receipt_id", counting({"company_id": cid, "record_type": "receipt_reversal",
                                                                                            "source_receipt_id": {"$in": originals}}))) if originals else set()
        self.offices, self.refunds = {office_id(cid, h): h for h in TAX_HEADS}, {source: h for h, source in REFUND_SOURCE.items()}
        self.fd_moves = {x["id"]: x for x in await find("fd_cash_movements", ids("id", rows["received"]), {"principal_returned": 1, "interest_received": 1})}
        self.sites = {s["id"]: s.get("name") or "" async for s in db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1})}
        self.saved = {x["key"]: x async for x in db.ca_tally_ledgers.find({"company_id": cid}, {"_id": 0})}
        self.own_state = (tax.state_of((await tax.settings(cid))["gstin"]) or (None, None))[0]
        self.settings, self.before_start, self.by_hand, self.tally_list = await ts.load(cid), [0, 0.0], {}, await tl.load(cid)
        await self.split_salary(rows)
        for head, row in await self.forfeits() + await self.tds_cuts():
            rows[head].append(row)
        for head in USED:
            for row in sorted(rows[head], key=lambda r: (r["date"], r["ref"] or "", r["id"] or "")):
                self.add(head, row)
        used = Counter(key for v in self.vouchers for key, _ in v["pairs"])   # a ledger is listed only when a voucher really uses it
        self.ledgers = {key: {**row, "uses": used[key]} for key, row in self.ledgers.items() if used[key]}
        self.decide()
        return self

    async def tds_cuts(self):
        """Pocket 7 / plan 10 Dec (Section 192): each slip's Salary TDS on the day its In Audit salary is first paid, an opposite Journal on the
        day that payment is reversed, and again on the next live In Audit payment (tds_events). An unpaid or cash-only slip has none."""
        import salary_tds
        from rejected_rule import counts
        if flag_state("SALARY_TDS_TALLY_V1") != "ENABLED":
            return []
        events, outside, part = await tds_events(self.cid, self.start, self.end)
        if not events and not outside and not part:
            return []
        sites = self.book.sites
        # Plan 12 Dec A2: a cancelled / rejected slip keeps the Journals already made from its payouts (a sent one and its reversal stay in
        # the CA's history); only its 'not booked' explanations below need a slip that still counts.
        query = {"company_id": self.cid, "is_deleted": {"$ne": True}, "id": {"$in": list(events) + list(outside) + list(part)},   # R-BUG-255: also a slip whose TDS was later removed
                 **({"$or": [{"site_id": {"$in": sites}}, {"site_costs.site_id": {"$in": sites}}]} if sites else {})}
        out = []
        for s in await db.salary_slips.find(query, {**salary_tds.SLIP_FIELDS, "site_costs": 1}).to_list(None):
            number = f"STDS-{s['month']}-{s['id'].replace('-', '')[:12]}"   # one number per slip (two staff in a month never clash)

            def shares(amount):   # a multi-site slip: each site gets its own share (a CA of one site sees only that)
                split = site_shares(paise(amount), s.get("site_costs"))
                rows = [(sid, p / 100, f"-{sid}", f"-{i + 1}") for i, (sid, p) in enumerate(split)] if split else [(s.get("site_id"), amount, "", "")]
                return [x for x in rows if not sites or x[0] in sites]
            if s["id"] in outside and counts(s) and salary_tds.slip_tds(s) > 0:
                for _, amount, _, _ in shares(salary_tds.slip_tds(s)):
                    self.tds_outside[0], self.tds_outside[1] = self.tds_outside[0] + 1, self.tds_outside[1] + amount
            if s["id"] in part and counts(s):   # Pocket 3: bank + cash in one period: the cash part is only explained (moves no figure)
                for _, amount, _, _ in shares(part[s["id"]]):
                    self.tds_cash_part[0], self.tds_cash_part[1] = self.tds_cash_part[0] + 1, money(self.tds_cash_part[1] + amount)
            for lane, cuts in (events.get(s["id"]) or {}).items():
                for day, sign, n, value in cuts:
                    if not self.start <= day <= self.end:
                        continue
                    again = f"-{'U' if sign < 0 else 'A'}{n}" if n else ""   # later Journals of the same slip: U = reversed, A = booked again
                    for sid, amount, rid, cut in shares(value):
                        if rid != lane:   # each site share follows its own lane (R-BUG-257)
                            continue
                        out.append(("salary", {"id": f"tdscut-{s['id']}{f'-{n}' if n else ''}{rid}", "head": "salary", "audit": True, "date": day,
                                               "ref": f"{number}{again}{cut}", "kind": "Salary TDS cut" if sign > 0 else "Salary TDS cut reversed", "mode": "",
                                               "detail": salary_tds.month_label(s["month"]) + ("" if sign > 0 else " (payment ulti hui)"), "name": s.get("staff_name") or "",
                                               "site_id": sid, "party_id": None, "amount": money(sign * amount), "tds_cut": True, "status": s.get("checked_status") or ""}))
        return out

    async def split_salary(self, rows):
        """Plan 10 Dec: a multi-site slip's salary payment (and its reversal) is shared like the slip's site cost, paisa-exact; the payment's own
        site keeps the entry number. A site CA gets only their sites' share, also of a payment booked on another site."""
        cid, sites = self.cid, self.book.sites
        have = {r["id"] for r in rows["salary"]}
        extra = [r for r in (await self.salary_elsewhere() if sites else []) if r["id"] not in have]   # R-BUG-209: never twice
        rows["salary"] += [r for r in extra if r["audit"]]
        self.not_audit |= {self.vid("salary", r) for r in extra if not r["audit"]}
        paid = [r for r in rows["salary"] if r.get("kind") == "Salary" and not r.get("tds_cut")]
        if not paid:
            return
        ids = [r["id"] for r in paid]
        links = await db.salary_payments.find({"company_id": cid, "$or": [{"id": {"$in": ids}}, {"source_payment_id": {"$in": ids}}]},
                                              {"_id": 0, "id": 1, "slip_id": 1, "source_payment_id": 1}).to_list(None)
        slip_of = {x.get("source_payment_id") or x["id"]: x["slip_id"] for x in links} | {x["id"]: x["slip_id"] for x in links}
        costs = {s["id"]: s.get("site_costs") async for s in db.salary_slips.find({"company_id": cid, "id": {"$in": list(set(slip_of.values()))}, "site_costs.1": {"$exists": True}},
                                                                                  {"_id": 0, "id": 1, "site_costs": 1})}
        running = await self.running_shares(costs)
        keep, mine = [], {id(r) for r in paid}
        for r in rows["salary"]:
            split = (running.get(r["id"]) or site_shares(paise(r["amount"]), costs.get(slip_of.get(r["id"])))) if id(r) in mine else None
            if not split:
                keep.append(r)
                continue
            own = r.get("site_id") if r.get("site_id") in {sid for sid, _ in split} else split[0][0]
            for i, (sid, p) in enumerate(split):
                if not sites or sid in sites:   # R-BUG-192: each site's share has its own voucher number (the payment's own site keeps it)
                    ref = r.get("ref") or ""
                    keep.append({**r, "id": r["id"] if sid == own else f"{r['id']}-{sid}", "site_id": sid, "amount": money(p / 100), "site_share": True,
                                 "ref": ref if sid == own else f"{ref[:36]}-S{i + 1}"})
        rows["salary"] = keep

    async def running_shares(self, costs):
        """Pocket 3 (R-BUG-197): a multi-site slip's payments split on the slip's running paid total, exactly like the staff ledger
        (payment_sources.running_payout_split), so every instalment's site shares match it to the paisa. payment id -> [(site, paise)]."""
        from fastapi import HTTPException
        from payment_sources import running_payout_split
        from rejected_rule import counting
        if not costs:
            return {}
        pays = await db.payments.find(counting({"company_id": self.cid, "is_deleted": {"$ne": True}, "payment_type": "staff_salary",
                                                "source_salary_slip_id": {"$in": list(costs)}}),
                                      {"_id": 0, "id": 1, "amount": 1, "payment_date": 1, "created_at": 1, "source_salary_slip_id": 1,
                                       "source_salary_payment_id": 1}).to_list(None)
        own = {x["id"]: x.get("site_costs") async for x in db.salary_payments.find(
            {"company_id": self.cid, "id": {"$in": [p["source_salary_payment_id"] for p in pays if p.get("source_salary_payment_id")]}}, {"_id": 0, "id": 1, "site_costs": 1})}
        out = {}
        for slip, slip_costs in costs.items():
            rows = [{**p, "amount": money(p.get("amount") or 0), "site_costs": own.get(p.get("source_salary_payment_id")) or slip_costs}
                    for p in pays if p["source_salary_slip_id"] == slip]
            try:
                split = running_payout_split(rows)
            except HTTPException:   # a slip without valid site allocations keeps the plain split
                continue
            payout_of = {p["id"]: p.get("source_salary_payment_id") for p in rows}
            for pid, parts in split.items():
                cents = [(sid, paise(v)) for sid, v in parts if paise(v)]
                if len(cents) > 1:
                    out[pid] = cents
                    if payout_of.get(pid):   # the same line read by its payroll payout id
                        out[payout_of[pid]] = cents
        return out

    async def salary_elsewhere(self):
        """A site CA: salary payments of a slip whose cost is shared with one of their sites, on whatever site booked (each kept like the Book does)."""
        from audit_book import NO_BANK, PAID_FROM_BANK, WHY_OUT, line, payment_head
        from rejected_rule import counting
        cid, sites = self.cid, self.book.sites
        slips = await db.salary_slips.distinct("id", {"company_id": cid, "site_costs.site_id": {"$in": sites}, "site_costs.1": {"$exists": True}})
        if not slips:
            return []
        found = await db.payments.find(counting({"company_id": cid, "is_deleted": {"$ne": True}, "source_salary_slip_id": {"$in": slips},
                                                 "payment_date": self.book.when}), {"_id": 0}).to_list(None)   # R-BUG-209: booked on any site
        ok = await self.book.cash_ok()
        out = []
        for p in found:
            head, kind = payment_head(p, ok)
            if head != "salary":
                continue
            inside = banked(p)
            out.append(line(p, "salary", inside, PAID_FROM_BANK if inside else WHY_OUT[CASH if p.get("is_cash") else NO_BANK],
                            date=p["payment_date"], ref=p.get("payment_no") or "", kind=kind, mode=BANK if inside else CASH,
                            bank_id=p.get("bank_account_id") if inside else None, detail=p.get("remarks") or "", amount=money(p.get("amount") or 0)))
        return out

    async def forfeits(self):
        """Pocket 6: each jama zabt of the period whose jama is an In Audit payment (bank, or cash / wallet where the Book allows it)."""
        from audit_book import party_head
        book = self.book
        found = await db.deposit_forfeits.find({"company_id": self.cid, "undone_at": None, "forfeit_date": book.when, **book.scope}, {"_id": 0}).to_list(None)
        if not found:
            return []
        deposits = {d["id"]: d for d in await db.payments.find({"company_id": self.cid, "id": {"$in": [f["payment_id"] for f in found]}},
                                                              {"_id": 0, "id": 1, "party_type": 1, "bank_account_id": 1, "is_cash": 1, "source_module": 1, "payment_no": 1}).to_list(None)}
        ok, out = await book.cash_ok(), []
        missing = list({f["party_id"] for f in found if f.get("party_id") not in self.parties})
        self.parties.update({p["id"]: p for p in await db.parties.find({"company_id": self.cid, "id": {"$in": missing}}, {"_id": 0, "id": 1, "name": 1, "gstin": 1, "pan": 1}).to_list(None)})
        for f in found:
            d = deposits.get(f["payment_id"]) or {}
            head = party_head(d.get("party_type") or "", ok)
            banked = d.get("bank_account_id") and not d.get("is_cash") and d.get("source_module") != "wallet_spend"
            if head not in ("subcontractor", "labour") and not banked:
                continue   # the jama itself never went to Tally
            ref = "/".join(x for x in (f.get("payment_no"), f"ZABT-{f['id'].replace('-', '')[:8]}") if x)[:40]   # each zabt of one jama has its own number
            out.append((head, {"id": f["id"], "head": head, "audit": True, "date": f["forfeit_date"], "ref": ref, "kind": "Jama zabt",
                               "mode": "", "detail": f.get("reason") or "", "site_id": f.get("site_id"), "party_id": f.get("party_id"),
                               "amount": money(f["amount"]), "deposit_zabt": True, "deposit_kind": f.get("deposit_kind"), "status": ""}))
        return out

    def decide(self):
        """T2: each used ledger is either found in the CA's Tally (exact Tally spelling), confirmed by hand, or to be made new; else undecided."""
        names = {x["name"].lower(): x["name"] for x in (self.tally_list or {}).get("ledgers", [])}
        for row in self.ledgers.values():
            decision = (self.saved.get(row["key"]) or {}).get("decision") or ""
            exact = names.get(row["name"].lower())
            if exact:   # it is in Tally already: never a second one
                row["name"], row["state"] = exact, "in_tally"
            elif decision == "new":
                row["state"] = "new"
            elif decision == "tally" and not names:
                row["state"] = "in_tally"
            elif row["key"] == "cash" and row["name"] == "Cash" and not names:
                row["state"] = "in_tally"   # every Tally company has the Cash ledger
            else:
                row["state"] = "not_found" if decision == "tally" else "undecided"
            row["decision"] = decision

    def types_used(self):
        return sorted({v["type"] for v in self.vouchers} | self.extra_types)

    def vtype(self, kind):
        return text(self.settings["voucher_types"].get(kind) or kind, 60)

    def gate(self):
        out = ts.gate(self.settings)
        open_rows = [r for r in self.ledgers.values() if r["state"] in ("undecided", "not_found")]
        if open_rows:
            out.append(f"{len(open_rows)} ledger ka faisla baaki hai: 'Tally me hai' chuniye ya 'Naya ledger banao' (group ke saath)")
        listed = {x["name"].lower() for x in (self.tally_list or {}).get("voucher_types", [])}
        kinds = self.types_used()
        used, ticked = [self.vtype(k) for k in kinds], self.settings["voucher_types_ok"] and set(kinds) <= set(self.settings["voucher_types_ok_for"])
        if used and not (all(n.lower() in listed for n in used) if listed else ticked):
            out.append("Voucher type ke naam pakke kijiye: " + ", ".join(used) + (" (Tally list me nahi mile)" if listed else ""))
        return out

    def vid(self, head, row):
        return f"sitepe-{self.cid}-{head}-{row['id']}"

    def add(self, head, row):
        party = (self.parties.get(row.get("party_id")) or {}).get("name") or row.get("name") or ""
        row = self.tagged(head, row)
        section, start, books = ts.section_of(head, row), self.settings["start_date"], self.settings["books_from"]
        vid = self.vid(head, row)
        if head == "govt" and (row.get("record_type") == "receipt_reversal" or row["id"] in self.cancelled):
            self.outcome[vid] = "cancelled"   # pocket 8: a cancelled receipt and its cancellation never go as two vouchers; a sent one comes in Sudhaar
            return
        if section and start and row["date"] < start:   # T1: before the Tally start date = never in a file
            self.before_start[0], self.before_start[1] = self.before_start[0] + 1, self.before_start[1] + abs(row["amount"] or 0)
            self.outcome[vid] = "before_start"
            return
        if section and not self.settings["sections"].get(section):   # T1: this section the CA enters in Tally by hand
            hand = self.by_hand.setdefault(section, [0, 0.0])
            hand[0], hand[1] = hand[0] + 1, hand[1] + abs(row["amount"] or 0)
            self.outcome[vid] = "by_hand"
            if section == "tax_paid":   # pocket 10: each tax entry held back by the switch is listed by name, with the reason
                self.skipped.append({"section": TITLES[head], "tally_section": section, "date": row["date"], "ref": row["ref"] or "", "party": party, "amount": row["amount"],
                                     "reason": f"Section '{ts.LABELS[section]}' band hai: CA khud Tally me karta hai (settings me 'File se bhejo' karne par file me jaayegi)"})
            return
        self.outcome[vid] = "skipped"
        try:
            if section and books and row["date"] < books:
                raise Skip("Tally books ki shuruaat (Books beginning) se pehle ki tareekh")
            if not paise(row["amount"]):
                raise Skip("Zero amount")
            pairs = [(key, money(value)) for key, value in self.pairs(head, row) if paise(value)]
            if sum(paise(v) for _, v in pairs) or len(pairs) < 2:
                raise Skip("The entry does not add up to zero")
        except Skip as why:
            self.skip_reason[vid] = str(why)
            self.skipped.append({"section": TITLES[head], "tally_section": section, "date": row["date"], "ref": row["ref"] or "", "party": party, "amount": row["amount"], "reason": str(why)})
            return
        cash = sum(paise(v) for key, v in pairs if key == "cash" or key.startswith("bank:"))
        kind = "Purchase" if head == "bills" else "Journal" if row.get("te_zabt") or row.get("deposit_zabt") or row.get("tds_cut") else "Payment" if cash < 0 else "Receipt"
        pairs.sort(key=lambda p: p[1] < 0 if kind == "Payment" else p[1] > 0)   # Payment: debit lines first; Receipt and Purchase: credit lines first
        doc = self.bills.get(row["id"]) or {}
        words = " | ".join(x for x in (f"SitePe {TITLES[head]}", row["ref"], party, row.get("ra_bill") and f"RA bill {row['ra_bill']}", row["kind"], row["detail"]) if x)
        self.outcome[vid] = "voucher"
        self.vouchers.append({"id": vid, "head": head, "entry_id": row["id"], "site_id": row.get("site_id"), "section": section, "type": kind, "date": row["date"], "number": text(row["ref"], 40),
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
                "debit": money(debit), "credit": money(credit), "balanced": paise(debit) == paise(credit), "problems": self.problems(), "notes": NOTES, "groups": self.groups(),
                "settings": self.settings, "gate": self.gate(), "sections": self.section_rows(), "types_used": self.types_used(),
                "tally_list": self.list_view(),
                "before_start": {"count": self.before_start[0], "amount": money(self.before_start[1])}}

    def list_view(self):
        doc = self.tally_list
        if not doc:
            return None
        return {"file_name": doc.get("file_name") or "", "uploaded_at": doc.get("uploaded_at"), "by": doc.get("uploaded_by_name") or "",
                "ledgers": [x["name"] for x in doc.get("ledgers", [])], "groups": [x["name"] for x in doc.get("groups", [])],
                "voucher_types": [x["name"] for x in doc.get("voucher_types", [])]}

    def section_rows(self):
        sent = Counter(v["section"] for v in self.vouchers)
        return [{"key": key, "label": label, "on": self.settings["sections"][key], "later": ts.LATER.get(key, ""), "vouchers": sent[key],
                 "by_hand": (self.by_hand.get(key) or [0])[0], "by_hand_amount": money((self.by_hand.get(key) or [0, 0.0])[1])} for key, label in ts.SECTIONS]

    # ── XML ───────────────────────────────────────────────────────────────────

    def name(self, key):
        return escape(self.ledgers[key]["name"], {'"': "&quot;"})

    def masters_xml(self, keys=None):
        """T2: only the ledgers marked 'Naya ledger banao'; a new party ledger carries its GSTIN, state and PAN. keys = only these (a batch)."""
        body = "".join(
            f'<TALLYMESSAGE xmlns:UDF="TallyUDF"><LEDGER NAME="{self.name(row["key"])}" ACTION="Create"><NAME.LIST><NAME>{self.name(row["key"])}</NAME></NAME.LIST>'
            f'<PARENT>{escape(row["group"])}</PARENT>{self.party_tax(row["key"])}</LEDGER></TALLYMESSAGE>\n'
            for row in self.ledgers.values() if row["state"] == "new" and (keys is None or row["key"] in keys))
        return envelope("All Masters", body)

    def party_tax(self, key):
        if not key.startswith("party:"):
            return ""
        party = self.parties.get(key[6:]) or {}
        state, pan = tax.state_of(party.get("gstin")), tax.clean(party.get("pan"))[:10]
        out = f"<INCOMETAXNUMBER>{escape(pan)}</INCOMETAXNUMBER>" if pan else ""
        if not state:
            return out + "<GSTREGISTRATIONTYPE>Unregistered</GSTREGISTRATIONTYPE>"
        gstin, since = escape(tax.clean(party["gstin"])), (self.settings["books_from"] or self.start).replace("-", "")
        return (out + f"<GSTREGISTRATIONTYPE>Regular</GSTREGISTRATIONTYPE><PARTYGSTIN>{gstin}</PARTYGSTIN><LEDSTATENAME>{escape(state[1])}</LEDSTATENAME>"
                f"<COUNTRYOFRESIDENCE>India</COUNTRYOFRESIDENCE><LEDGSTREGDETAILS.LIST><APPLICABLEFROM>{since}</APPLICABLEFROM>"
                f"<GSTREGISTRATIONTYPE>Regular</GSTREGISTRATIONTYPE><STATE>{escape(state[1])}</STATE><GSTIN>{gstin}</GSTIN></LEDGSTREGDETAILS.LIST>")

    def vouchers_xml(self, vouchers=None, extra=""):
        """extra = ready-made voucher messages (T4 reversal vouchers) put after these vouchers in the same file."""
        out = [voucher_xml(v.get("guid") or v["id"], self.vtype(v["type"]), v["date"], v["number"], v["reference"], v["party"] and self.ledgers[v["party"]]["name"],
                           v["narration"], [(self.ledgers[key]["name"], value) for key, value in v["pairs"]]) for v in (self.vouchers if vouchers is None else vouchers)]
        return envelope("Vouchers", "".join(out) + extra)


def voucher_xml(guid, vtype, date, number, reference, party, narration, entries):
    """One voucher; entries are (Tally ledger name, value), value > 0 = debit. Tally: debit is negative, credit is positive."""
    quote = {'"': "&quot;"}
    lines = "".join(f'<ALLLEDGERENTRIES.LIST><LEDGERNAME>{escape(name, quote)}</LEDGERNAME><ISDEEMEDPOSITIVE>{"Yes" if value > 0 else "No"}</ISDEEMEDPOSITIVE>'
                    f'<AMOUNT>{-value:.2f}</AMOUNT></ALLLEDGERENTRIES.LIST>' for name, value in entries)
    return (f'<TALLYMESSAGE xmlns:UDF="TallyUDF"><VOUCHER REMOTEID="{escape(guid)}" VCHTYPE="{escape(vtype, quote)}" ACTION="Create" OBJVIEW="Accounting Voucher View">'
            f'<DATE>{date.replace("-", "")}</DATE><GUID>{escape(guid)}</GUID><VOUCHERTYPENAME>{escape(vtype)}</VOUCHERTYPENAME>'
            + (f'<VOUCHERNUMBER>{escape(number)}</VOUCHERNUMBER>' if number else "") + (f'<REFERENCE>{escape(reference)}</REFERENCE>' if reference else "")
            + (f'<PARTYLEDGERNAME>{escape(party, quote)}</PARTYLEDGERNAME>' if party else "")
            + f'<PERSISTEDVIEW>Accounting Voucher View</PERSISTEDVIEW><ISINVOICE>No</ISINVOICE><NARRATION>{escape(narration)}</NARRATION>{lines}</VOUCHER></TALLYMESSAGE>\n')


def envelope(report, body):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<ENVELOPE><HEADER><TALLYREQUEST>Import Data</TALLYREQUEST></HEADER><BODY><IMPORTDATA>'
            f'<REQUESTDESC><REPORTNAME>{report}</REPORTNAME></REQUESTDESC><REQUESTDATA>\n{body}</REQUESTDATA></IMPORTDATA></BODY></ENVELOPE>\n')


async def preview(user, start, end, site_ids=None):
    maker = await Maker(user, start, end, site_ids).load()
    register = await tr.mark(maker)   # first: it adds the voucher types of queued reversals
    return {**maker.preview(), "register": register}


async def package(user, start, end, site_ids=None):
    """T3: a Tally file is made only as a numbered batch, so that the register knows every voucher that left SitePe."""
    need(user, "export")
    raise HTTPException(409, "Tally file ab numbered batch se banti hai: 'Naya batch banao' dabaiye")


async def new_batch(user, start, end, site_ids=None, backup_ok=False):
    need(user, "export")
    return await tr.create(await Maker(user, start, end, site_ids).load(), user, backup_ok)


async def batch_file(user, batch_id, backup_ok=False):
    need(user, "export")
    content, name = await tr.file_of(user, batch_id, backup_ok)
    await create_audit_log(user["company_id"], "audit_book", "tally_batch", "download", user["id"], user.get("name", ""), after_data={"batch_id": batch_id, "file": name})
    return content, name


async def batch_history(user, page, q):
    need(user, "view")
    await tr.heal(user["company_id"])
    return await tr.history(user, page, q)


async def batch_entries(user, batch_id):
    need(user, "view")
    return await tr.entries_of(user, batch_id)


async def batch_entries_file(user, batch_id):
    need(user, "export")
    content, name = tr.entries_xlsx(await tr.entries_of(user, batch_id))
    await create_audit_log(user["company_id"], "audit_book", "tally_batch", "entries_download", user["id"], user.get("name", ""), after_data={"batch_id": batch_id, "file": name})
    return content, name


async def batch_imported(user, batch_id, created, errors, altered=0):
    need(user, "export")
    return await tr.confirm(user, batch_id, created, errors, altered)


async def correction(user, start, end, site_ids, voucher_id, action):
    """T4: the CA's choice on one Sudhaar item (reverse / manual / undo)."""
    need(user, "export")
    return await tr.correct(await Maker(user, start, end, site_ids).load(), voucher_id, action, user)


async def daybook_match(user, start, end, site_ids, entry_key, action):
    """T5: the CA's word on an entry that looks like a voucher already in Tally."""
    need(user, "export")
    from . import tally_daybook as td
    maker = await Maker(user, start, end, site_ids).load()
    await tr.mark(maker)
    return await td.decide(maker, entry_key, action, user, tr.fingerprint, tr.entry_row)


async def batch_cancel(user, batch_id):
    need(user, "export")
    return await tr.cancel(user, batch_id)


async def save_names(user, rows):
    """The Owner / CA writes the exact ledger name and group used in their Tally, so no second ledger is made there."""
    now = datetime.now(timezone.utc).isoformat()
    listed = {g["name"] for g in ((await tl.load(user["company_id"])) or {}).get("groups", [])}
    for row in rows[:2000]:
        name, decision = text(row.name, 90), getattr(row, "decision", None)
        group = row.group if row.group in GROUPS or row.group in listed else None
        if not row.key or len(row.key) > 160:
            continue
        if not name and not group and not decision:
            await db.ca_tally_ledgers.update_one({"company_id": user["company_id"], "key": row.key}, {"$set": {"name": "", "group": None, "decision": None, "updated_at": now}})
            continue
        await db.ca_tally_ledgers.update_one({"company_id": user["company_id"], "key": row.key}, {"$set": {
            "id": f"{user['company_id']}:{row.key}", "name": name, "group": group, "decision": decision, "updated_by": user["id"], "updated_at": now}}, upsert=True)
    await create_audit_log(user["company_id"], "audit_book", "tally_ledgers", "update", user["id"], user.get("name", ""), after_data={"ledgers": len(rows)})
    return {"message": "Tally names saved"}
