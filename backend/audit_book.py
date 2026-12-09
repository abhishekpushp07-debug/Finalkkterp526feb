"""Audit (CA) book: only what is shown to the government / CA. Read-only: it never changes an entry.

Owner rules 2026-11-24. IN = everything paid from or received in a bank account; every payment to a subcontractor / labour
contractor (cash and wallet too); Daily Kharch and wallet category spend; every BG charge; bills (and challans not yet billed)
that have GST or the Audit switch ON; govt receipts with every deduction; the P2 amount sent to the supplier.
OUT = every other cash / wallet payment, PC, P2 commission and P2 money received.
A rupee sits in exactly one section. "Left out" is read only by the Owner / Super Admin and is never exported."""
import asyncio
from datetime import datetime, timezone

from fastapi import HTTPException

from bank_ledger import bank_book, bank_specs, exclude_mirrored, _compute_bank_book
from deps import db, get_labour_party_types
from ledger_periods import validate_period
from payment_mirrors import ADVANCE_MODULES, SALARY_MODULES
from profit_rules import pc_match
from supplier_settlement import external_bill_query, money
from payment_tds import ONLY_TDS, PAYMENT, kind_of, tds_of
from transaction_queries import site_scope
from rejected_rule import counting_for

LIMIT = 20000
ACTIONS = ("view", "export")
CASH_OK = {"subcontractor", "labour_contractor", "labour"}
HIDE = {"_id": 0, "_mirror": 0, "_bg": 0, "attachments": 0, "line_items": 0, "edits": 0, "attachment": 0}
OWN_SCOPE = ("pc_entries", "p2_expenses")  # the report reader does not know these; both carry site_id

BANK, CASH, WALLET, NO_BANK = "Bank", "Cash", "Wallet", "No bank account"
PAID_FROM_BANK = "Paid from a bank account"
WHY_OUT = {WALLET: "Wallet spend to a party (only subcontractor / labour are in Audit)", CASH: "Paid in cash",
           NO_BANK: "No bank account on the entry"}

# key, title, group, rule shown on the screen
SECTIONS = [
    ("bills", "Bills with GST", "documents", "A bill is in Audit when it has GST, or when its Audit switch is ON."),
    ("challans", "Challans with GST (bill not made yet)", "documents", "Same rule as bills. Shown apart and never added to the Bills total."),
    ("supplier", "Supplier and other party payments", "paid", "Only payments made from a bank account."),
    ("subcontractor", "Subcontractor payments", "paid", "Every payment: bank, cash and wallet. Taken as inclusive of GST."),
    ("labour", "Labour payments", "paid", "Every payment: bank, cash and wallet. Taken as inclusive of GST."),
    ("salary", "Salary and staff advance", "paid", "Only what was paid from a bank account."),
    ("expenses", "Daily Kharch and wallet category spend", "paid", "Daily Kharch, wallet category spend and expenses paid from a bank account."),
    ("loan", "Loan repayment and interest", "paid", "Only repayments made from a bank account, split into principal and interest."),
    ("bg", "BG commission and charges", "paid", "Every BG charge."),
    ("p2", "P2 amount sent to supplier", "paid", "The bill amount of each P2 deal, on the deal date. Commission and money received stay out."),
    ("other_out", "FD placed and Individual TDS deposited", "paid", "Other money that left a bank account."),
    ("govt", "Govt receipts with deductions", "received", "Every govt receipt with Govt TDS, GST, retention and other deductions."),
    ("received", "Other money received in bank", "received", "Loans received, FD released and other income that came into a bank account."),
    ("pc", "PC", "left_only", "PC is never in Audit."),
]
KEYS = [s[0] for s in SECTIONS]
D, T, M = "date", "text", "money"
PAYMENT_COLS = [["date", "Date", D], ["ref", "Payment no", T], ["party", "Party", T], ["kind", "Type", T], ["site", "Site", T], ["mode", "Mode", T],
                ["bank", "Bank / wallet", T], ["detail", "Remarks", T], ["amount", "Amount", M], ["status", "Checking", T]]
BILL_COLS = [["date", "Date", D], ["ref", "No", T], ["party", "Party", T], ["gstin", "GSTIN", T], ["site", "Site", T], ["taxable", "Before GST", M],
             ["gst", "GST", M], ["amount", "Total", M], ["reason", "Why", T], ["status", "Checking", T]]
COLUMNS = {
    "bills": BILL_COLS, "challans": BILL_COLS, "supplier": PAYMENT_COLS, "subcontractor": PAYMENT_COLS, "labour": PAYMENT_COLS, "salary": PAYMENT_COLS,
    "expenses": [["date", "Date", D], ["ref", "No", T], ["party", "Paid to", T], ["kind", "Category", T], ["site", "Site", T], ["mode", "Mode", T],
                 ["bank", "Bank / wallet", T], ["detail", "Remarks", T], ["amount", "Amount", M], ["status", "Checking", T]],
    "loan": [["date", "Date", D], ["ref", "Loan no", T], ["party", "Lender", T], ["kind", "Type", T], ["mode", "Mode", T], ["bank", "Bank", T],
             ["principal", "Principal", M], ["interest", "Interest", M], ["amount", "Total", M], ["detail", "Remarks", T]],
    "bg": [["date", "Date", D], ["ref", "BG no", T], ["kind", "Charge", T], ["site", "Site", T], ["mode", "Mode", T], ["bank", "Bank", T],
           ["base", "Charge", M], ["gst", "GST", M], ["amount", "Total", M], ["detail", "Remarks", T], ["status", "Checking", T]],
    "p2": [["date", "Date", D], ["ref", "No", T], ["party", "Supplier", T], ["kind", "Type", T], ["mode", "Mode", T], ["amount", "Amount", M],
           ["detail", "Remarks", T], ["status", "Checking", T]],
    "other_out": [["date", "Date", D], ["ref", "No", T], ["kind", "Type", T], ["party", "Party", T], ["bank", "Bank", T], ["amount", "Amount", M], ["detail", "Remarks", T]],
    "govt": [["date", "Date", D], ["ref", "Receipt no", T], ["ra_bill", "RA bill", T], ["kind", "Type", T], ["site", "Site", T], ["gross", "Gross", M],
             ["tds", "Govt TDS", M], ["gst", "GST", M], ["retention", "Retention", M], ["other", "Other", M], ["amount", "Net received", M], ["bank", "Bank", T],
             ["status", "Checking", T]],
    "received": [["date", "Date", D], ["ref", "No", T], ["kind", "Type", T], ["party", "From", T], ["site", "Site", T], ["mode", "Mode", T],
                 ["bank", "Bank", T], ["amount", "Amount", M], ["detail", "Remarks", T]],
    "pc": [["date", "Date", D], ["ref", "PC no", T], ["party", "Officer", T], ["site", "Site", T], ["mode", "Mode", T], ["amount", "Amount", M],
           ["detail", "Remarks", T], ["status", "Checking", T]],
}
EXTRAS = {"bills": ("taxable", "gst"), "challans": ("taxable", "gst"), "loan": ("principal", "interest"), "bg": ("base", "gst"),
          "govt": ("gross", "tds", "gst", "retention", "other")}
BASIS = ("Audit shows only what is shown to the government. Bank entries are the same entries as the Bank Book. "
         "A reversed entry stays with its minus entry, so the two cancel. Monthly FD interest that has not come into a bank is not listed.")


def boss(user):
    """Owner or Super Admin. A CA-only sign-in is never one, whatever role it is given."""
    return bool(user and not user.get("ca_only") and (user.get("is_owner") or user.get("is_super_admin")))


def can(user, action):
    return bool(user and (boss(user) or f"finance.audit_book.{action}" in (user.get("permission_keys") or [])))


def need(user, action):
    if not can(user, action):
        raise HTTPException(403, "You do not have the Audit (CA) right. Ask the Owner for it.")


def sees_left_out(user):
    return boss(user)


def rights(user):
    return {**{a: can(user, a) for a in ACTIONS}, "left_out": sees_left_out(user)}


def payment_head(p, cash_ok):
    module, kind, ptype = p.get("source_module"), p.get("party_type") or "", p.get("payment_type") or ""
    if module in SALARY_MODULES or ptype == "staff_salary":
        return "salary", "Salary"
    if module in ADVANCE_MODULES or ptype == "staff_advance":
        return "salary", "Staff advance"
    if module == "loan" or ptype == "loan_repayment":
        return "loan", "Loan repayment"
    if kind == "staff":
        return "salary", "Staff"
    return party_head(kind, cash_ok), kind.replace("_", " ").capitalize() or "Other"


def party_head(kind, cash_ok):
    return "subcontractor" if "subcontract" in (kind or "") else "labour" if kind in cash_ok else "supplier"


def line(doc, head, audit, reason, **fields):
    return {"id": doc.get("id"), "head": head, "audit": bool(audit), "reason": reason, "status": doc.get("checked_status") or "",
            "site_id": doc.get("site_id"), "party_id": doc.get("party_id"), "kind": "", "mode": "", "detail": "", "ref": "", **fields}


class Book:
    def __init__(self, user, start, end, site_ids=None):
        if not start or not end:
            raise HTTPException(400, "Choose both the From and the To date")
        validate_period(start, end)
        self.cid, self.start, self.end = user["company_id"], start, end
        self.scope = site_scope(user, ",".join(site_ids) if site_ids else None)
        self.sites = self.scope.get("site_id", {}).get("$in")
        self.when = {"$gte": start, "$lte": end}
        self._tasks = {}

    def once(self, key, make):
        if key not in self._tasks:
            self._tasks[key] = asyncio.ensure_future(make())
        return self._tasks[key]

    def prefix(self, collection):
        """Site scope exactly as the Bank Book applies it."""
        if not self.sites:
            return []
        if collection in OWN_SCOPE:
            return [{"$match": self.scope}]
        from access_control.report_reader import report_reader
        return report_reader(db, {"company_id": self.cid, "assigned_site_ids": self.sites}, ",".join(self.sites))[collection].prefix()

    async def read(self, collection, pipeline):
        rows = await db[collection].aggregate([*pipeline, {"$project": HIDE}], maxTimeMS=30000).to_list(LIMIT + 1)
        if len(rows) > LIMIT:
            raise HTTPException(409, "Too many entries for one Audit book. Choose a shorter period.")
        return rows

    async def find(self, collection, date_field, extra=None, stages=None):
        return await self.read(collection, [{"$match": counting_for(collection, {"company_id": self.cid, "is_deleted": {"$ne": True}, date_field: self.when, **(extra or {})})},
                                            *self.prefix(collection), *(stages or [])])

    # ── shared sources ────────────────────────────────────────────────────────

    def bank(self):
        return self.once("bank", self._bank)

    async def _bank(self):
        """Every posted bank entry of the period, from the same source list as the Bank Book."""
        accounts = await db.bank_accounts.find({"company_id": self.cid}, {"_id": 0, "id": 1, "bank_name": 1, "account_no": 1}).to_list(None)
        ids = [a["id"] for a in accounts]

        async def one(spec):
            collection, field, amount, direction, filters, stages = spec
            docs = await self.read(collection, [{"$match": counting_for(collection, {"company_id": self.cid, "is_deleted": {"$ne": True}, **filters, field: self.when})},
                                                *stages, {"$match": {"bank_account_id": {"$in": ids}}}])
            return collection, direction, sum(d.get(amount) or 0 for d in docs), docs
        found = await asyncio.gather(*(one(spec) for spec in bank_specs(self.cid, self.sites)))
        paid = sum(total for _, direction, total, _ in found if direction == "debit")
        received = sum(total for _, direction, total, _ in found if direction == "credit")
        return {"lines": {collection: {d["id"]: d for d in docs} for collection, _, _, docs in found},
                "paid": money(paid), "received": money(received), "accounts": {a["id"]: a for a in accounts}}

    def cash_ok(self):
        async def load():
            return CASH_OK | set(await get_labour_party_types(self.cid))
        return self.once("cash_ok", load)

    async def party_types(self, ids):
        ids = [i for i in set(ids) if i]
        if not ids:
            return {}
        return {p["id"]: p.get("party_type") or "" async for p in db.parties.find({"company_id": self.cid, "id": {"$in": ids}}, {"_id": 0, "id": 1, "party_type": 1})}

    # ── loaders: each returns rows tagged with the section (head) they belong to ──

    async def payments(self):
        bank, docs, ok = await asyncio.gather(self.bank(), self.find("payments", "payment_date"), self.cash_ok())
        banked, rows = bank["lines"]["payments"], []
        for p in {**{d["id"]: d for d in docs}, **banked}.values():
            if kind_of(p) == ONLY_TDS:
                continue   # all of it went to Govt: listed under "TDS deposited"
            head, kind = payment_head(p, ok)
            in_bank = p["id"] in banked
            mode = BANK if in_bank else WALLET if p.get("source_module") == "wallet_spend" else CASH if p.get("is_cash") else NO_BANK
            allowed = head in ("subcontractor", "labour")
            reason = PAID_FROM_BANK if in_bank else "Subcontractor / labour: cash and wallet are allowed" if allowed else WHY_OUT[mode]
            rows.append(line(p, head, in_bank or allowed, reason, date=p["payment_date"], ref=p.get("payment_no") or "", kind=kind, mode=mode,
                             bank_id=p.get("bank_account_id") if in_bank else None, wallet=p.get("wallet_name") or "", detail=p.get("remarks") or "",
                             amount=money((p.get("amount") or 0) - tds_of(p)), principal=money(p.get("allocation_principal") or 0),
                             interest=money(p.get("allocation_interest") or 0), loan_id=p.get("source_loan_id"), tax_period=p.get("tax_period") or "", challan=p.get("reference_no") or "", link=f"/payments/{p['id']}",
                             purpose=p.get("payment_purpose") or "", deposit_kind=p.get("deposit_kind") or ""))
        return rows

    async def salary_payments(self):
        """Salary paid without a payment row of its own (older entries)."""
        bank, docs = await asyncio.gather(self.bank(), self.find("salary_payments", "payment_date", stages=exclude_mirrored("source_salary_payment_id")))
        banked = bank["lines"]["salary_payments"]
        return [line(s, "salary", s["id"] in banked, PAID_FROM_BANK if s["id"] in banked else WHY_OUT[CASH if s.get("payment_mode") == "cash" else NO_BANK],
                     date=s["payment_date"], ref=s.get("pay_no") or "", name=s.get("staff_name") or "", kind="Salary",
                     mode=BANK if s["id"] in banked else CASH if s.get("payment_mode") == "cash" else NO_BANK,
                     bank_id=s.get("bank_account_id") if s["id"] in banked else None, detail=s.get("remarks") or "", amount=money(s.get("amount") or 0))
                for s in {**{d["id"]: d for d in docs}, **banked}.values()]

    async def loan_payments(self):
        """Loan repayments without a payment row of their own (older entries)."""
        bank, docs = await asyncio.gather(self.bank(), self.find("loan_payments_v2", "date", stages=exclude_mirrored("source_loan_payment_id")))
        banked = bank["lines"]["loan_payments_v2"]
        return [line(p, "loan", p["id"] in banked, PAID_FROM_BANK if p["id"] in banked else WHY_OUT[NO_BANK if p.get("bank_account_id") else CASH],
                     date=p["date"], kind="Loan repayment", mode=BANK if p["id"] in banked else NO_BANK if p.get("bank_account_id") else CASH,
                     bank_id=p.get("bank_account_id") if p["id"] in banked else None, detail=p.get("remarks") or "",
                     amount=money(p.get("amount_total") or 0), principal=money(p.get("allocation_principal") or 0),
                     interest=money(p.get("allocation_interest") or 0), loan_id=p.get("loan_id"))
                for p in {**{d["id"]: d for d in docs}, **banked}.values()]

    async def expenses(self):
        bank, docs, wallet, ok = await asyncio.gather(
            self.bank(), self.find("expenses", "expense_date", {"salary_payment_id": {"$exists": False}}, exclude_mirrored("source_expense_id")),
            self.find("roznamcha_expenses", "expense_date"), self.cash_ok())
        banked = bank["lines"]["expenses"]
        docs = list({**{d["id"]: d for d in docs}, **banked}.values())
        wallet = [w for w in wallet if not (w.get("party_id") and w.get("wallet_payment_id"))]  # its payment row already carries the money
        types = await self.party_types([r.get("party_id") for r in docs + wallet])
        numbers = {x["expense_id"]: x.get("entry_no") async for x in db.roznamcha_entries.find(
            {"company_id": self.cid, "expense_id": {"$in": [w["id"] for w in wallet]}}, {"_id": 0, "expense_id": 1, "entry_no": 1})} if wallet else {}
        rows = []
        for e in docs:
            in_bank, salary = e["id"] in banked, e.get("expense_type") == "salary"
            to_party = bool(e.get("party_id")) and party_head(types.get(e["party_id"]), ok) == "supplier"
            mode = BANK if in_bank else WALLET if e.get("wallet_id") else CASH
            audit = in_bank or not (salary or to_party)
            reason = PAID_FROM_BANK if in_bank else WHY_OUT[CASH] if salary else "Cash to a party (only subcontractor / labour are in Audit)" if to_party else "Daily Kharch"
            rows.append(line(e, "salary" if salary else "expenses", audit, reason, date=e["expense_date"], ref=e.get("expense_no") or "",
                             name=e.get("paid_to") or e.get("description") or "", kind="Salary (expense entry)" if salary else e.get("category") or "Other",
                             mode=mode, bank_id=e.get("bank_account_id") if in_bank else None, wallet=e.get("wallet_name") or "",
                             detail=e.get("remarks") or "", amount=money(e.get("amount") or 0), link=f"/expenses/{e.get('reverses_expense_id') or e['id']}"))
        for w in wallet:
            head = party_head(types.get(w.get("party_id")), ok) if w.get("party_id") else "expenses"
            audit = head != "supplier"
            reason = "Wallet category spend" if head == "expenses" else "Subcontractor / labour: cash and wallet are allowed" if audit else WHY_OUT[WALLET]
            rows.append(line(w, head, audit, reason, date=w["expense_date"], ref=numbers.get(w["id"]) or "", name=w.get("paid_to") or "",
                             kind=w.get("category") or "Other", mode=WALLET, wallet=w.get("wallet_name") or "", detail=w.get("remarks") or w.get("purpose") or "",
                             amount=money(w.get("amount") or 0)))
        return rows

    async def bills(self):
        return [self.document(b, "bills", b["bill_date"], b.get("bill_no"), b.get("tax_amount") if b.get("tax_amount") is not None else b.get("gst_amount"),
                              f"/bills/{b['id']}") for b in await self.find("bills", "bill_date", external_bill_query())]

    async def challans(self):
        docs = await self.find("challans", "challan_date", {"status": {"$nin": ["converted", "draft", "rejected"]}, "checked_status": {"$ne": "rejected"}})
        return [self.document(c, "challans", c["challan_date"], c.get("challan_no"), c.get("gst_amount"), f"/challans/{c['id']}")
                for c in docs if not c.get("bill_ids")]

    @staticmethod
    def document(doc, head, when, number, tax, link):
        gst = money(tax or 0)
        total = money(doc.get("grand_total") if doc.get("grand_total") is not None else doc.get("total_amount") or 0)
        switch = doc.get("is_audit") is True
        reason = "Has GST" if gst > 0 else "Audit switch is ON" if switch else "No GST and the Audit switch is off"
        return line(doc, head, gst > 0 or switch, reason, date=when, ref=number or "", kind=reason,
                    taxable=money(total - gst), gst=gst, amount=total, link=link)

    async def bg(self):
        bank, docs = await asyncio.gather(self.bank(), self.find("bg_charges", "charge_date"))
        banked = bank["lines"]["bg_charges"]
        return [line(c, "bg", True, "BG charge", date=c["charge_date"], ref=c.get("bg_number") or "", kind=(c.get("charge_type") or "Charge").capitalize(),
                     mode=BANK if c["id"] in banked else "", bank_id=(banked.get(c["id"]) or {}).get("bank_account_id"),
                     detail=c.get("remarks") or c.get("payment_reference") or "", base=money(c.get("amount") or 0), gst=money(c.get("gst_amount") or 0),
                     amount=money(c.get("total_amount") or 0), link="/bg") for c in {**{d["id"]: d for d in docs}, **banked}.values()]

    async def other_out(self):
        lines = (await self.bank())["lines"]
        rows = [line(f, "other_out", True, PAID_FROM_BANK, date=f["start_date"], ref=f.get("fd_number") or "", kind="FD placed", mode=BANK,
                     bank_id=f.get("bank_account_id"), name=f.get("bank_name") or "", detail=f.get("remarks") or "", amount=money(f.get("principal_amount") or 0),
                     link="/fd") for f in lines["fd_master"].values()]
        rows += [line(t, "other_out", True, PAID_FROM_BANK, date=t["remittance_date"], ref=t.get("reference") or t.get("reference_no") or "", kind="Individual TDS deposited",
                      mode=BANK, bank_id=t.get("bank_account_id"), detail=t.get("remarks") or t.get("reason") or "", amount=money(t.get("amount") or 0))
                 for t in lines["bill_withholding_remittances"].values()]
        # Payment + TDS / Only TDS: the TDS part of the payment, with its challan no.; the party part stays with the party's payments
        rows += [line(p, "other_out", True, PAID_FROM_BANK, date=p["payment_date"], ref=p.get("tds_challan_no") or "", kind="Individual TDS deposited", mode=BANK,
                      bank_id=p.get("bank_account_id"), detail=" · ".join(x for x in (p.get("payment_no"), p.get("remarks")) if x), amount=tds_of(p),
                      link=f"/payments/{p['id']}", from_payment=True, **{"id": f"{p['id']}:tds"})
                 for p in lines["payments"].values() if kind_of(p) != PAYMENT]
        # Salary TDS (staff slips) deposited with the Govt; a cancelled deposit stays with its own minus line
        rows += [line(t, "other_out", True, PAID_FROM_BANK, date=t["deposit_date"], ref=t.get("reference") or "", mode=BANK, bank_id=t.get("bank_account_id"),
                      kind="Salary TDS deposit cancelled" if (t.get("amount") or 0) < 0 else "Salary TDS deposited", name=t.get("staff_summary") or "",
                      detail=" · ".join(x for x in (t.get("deposit_no"), t.get("months"), t.get("remarks") or t.get("reason")) if x),
                      amount=money(t.get("amount") or 0), link="/reports/tds-register")
                 for t in lines.get("salary_tds_deposits", {}).values()]
        return rows

    async def govt(self):
        bank, docs = await asyncio.gather(self.bank(), self.find("govt_receipts", "receipt_date"))
        banked = bank["lines"]["govt_receipts"]
        kinds = {"collection": "Later collection", "collection_reversal": "Collection reversed"}
        return [line(g, "govt", True, "Govt receipt", date=g["receipt_date"], ref=g.get("receipt_no") or "", ra_bill=g.get("ra_bill_no") or "",
                     kind=kinds.get(g.get("record_type"), "Receipt"), mode=BANK if g["id"] in banked else NO_BANK,
                     bank_id=g.get("bank_account_id") if g["id"] in banked else None, detail=g.get("remarks") or "",
                     gross=money(g.get("gross_amount") or 0), tds=money(g.get("tds_deduction") or 0), gst=money(g.get("gst_deduction") or 0),
                     retention=money(g.get("retention_deduction") or 0), other=money(g.get("other_deduction") or 0), amount=money(g.get("net_amount") or 0),
                     source_id=g.get("source_receipt_id") or g["id"], record_type=g.get("record_type") or "original",
                     link=f"/receipts/{g.get('source_receipt_id') or g['id']}") for g in {**{d["id"]: d for d in docs}, **banked}.values()]

    async def received(self):
        bank, income, loans = await asyncio.gather(self.bank(), self.find("other_income", "income_date", {"auto_source": {"$ne": "fd_interest"}}),
                                                   self.find("loan_disbursements_v2", "date"))
        lines = bank["lines"]
        rows = []
        for d in {**{x["id"]: x for x in loans}, **lines["loan_disbursements_v2"]}.values():
            in_bank = d["id"] in lines["loan_disbursements_v2"]
            rows.append(line(d, "received", in_bank, "Received in a bank account" if in_bank else "Loan received in cash (Factory wallet)"
                             if d.get("is_cash") else "Loan received without a bank account", date=d["date"],
                             ref=d.get("reference") or "", kind="Loan received", mode=BANK if in_bank else CASH if d.get("is_cash") else NO_BANK,
                             bank_id=d.get("bank_account_id") if in_bank else None, detail=d.get("remarks") or "", amount=money(d.get("amount") or 0),
                             loan_id=d.get("loan_id")))
        for f in lines["fd_cash_movements"].values():
            rows.append(line(f, "received", True, "Received in a bank account", date=f["movement_date"], ref=f.get("fd_number") or "", kind="FD released",
                             mode=BANK, bank_id=f.get("bank_account_id"), amount=money(f.get("amount") or 0), link="/fd",
                             detail=f"Principal {money(f.get('principal_returned') or 0)} + interest {money(f.get('interest_received') or 0)}"))
        for o in {**{x["id"]: x for x in income}, **lines["other_income"]}.values():
            in_bank = o["id"] in lines["other_income"]
            common = dict(date=o["income_date"], ref=o.get("entry_no") or "", name=o.get("received_from") or "", kind="Other income",
                          detail=" · ".join(x for x in (o.get("income_source"), o.get("remarks")) if x), source=o.get("income_source") or "", refund_fy=o.get("refund_fy") or "")
            if money(o.get("bank_amount") or 0):
                rows.append(line(o, "received", in_bank, "Received in a bank account" if in_bank else WHY_OUT[NO_BANK], mode=BANK if in_bank else NO_BANK,
                                 bank_id=o.get("bank_account_id") if in_bank else None, amount=money(o["bank_amount"]), **common))
            if money(o.get("cash_amount") or 0):
                rows.append(line(o, "received", False, "Received in cash", mode=CASH, amount=money(o["cash_amount"]), **{**common, "id": f"{o['id']}:cash"}))
        return rows

    async def p2(self):
        deals, costs, receipts = await asyncio.gather(self.find("p2_deals", "deal_date"), self.find("p2_expenses", "expense_date"),
                                                      self.find("p2_receipts", "receipt_date"))
        rows = [line(d, "p2", True, "Sent to the supplier from the account", date=d["deal_date"], ref=d.get("deal_no") or "", name=d.get("counterparty_name") or "",
                     kind="Amount sent to supplier", mode="Account", detail=d.get("notes") or "", amount=money(d.get("bill_amount") or 0), link=f"/p2/{d['id']}",
                     site_id=d.get("office_site_id")) for d in deals if d.get("status") != "CANCELLED"]
        rows += [line(c, "p2", False, "P2 commission is not in Audit", date=c["expense_date"], ref=c.get("purpose") or "", name=c.get("paid_to") or "",
                      kind="P2 commission", detail=c.get("remarks") or c.get("reason") or "", amount=money(c.get("amount") or 0)) for c in costs]
        rows += [line(r, "p2", False, "P2 money received is not in Audit", date=r["receipt_date"], ref=r.get("receipt_no") or "", kind="P2 money received",
                      mode=(r.get("mode") or "").capitalize(), bank_id=r.get("bank_account_id"), detail=r.get("remarks") or r.get("reference_no") or "",
                      amount=money(r.get("amount_received") or 0), link=f"/p2/{r.get('p2_deal_id')}") for r in receipts]
        return rows

    async def pc(self):
        docs = await db.pc_entries.find(pc_match(self.cid, self.start, self.end, self.sites), {"_id": 0}).to_list(LIMIT)
        return [line(p, "pc", False, "PC is never in Audit", date=p["pc_date"], ref=p.get("pc_no") or "", name=p.get("officer_name") or "", kind="PC",
                     mode="Factory wallet" if p.get("factory_cash") else CASH if p.get("is_cash") else "Not cash", detail=p.get("remarks") or "", amount=money(p.get("amount") or 0), link="/pc") for p in docs]

    LOADERS = {"bills": ("bills",), "challans": ("challans",), "supplier": ("payments", "expenses"), "subcontractor": ("payments", "expenses"),
               "labour": ("payments", "expenses"), "salary": ("payments", "expenses", "salary_payments"), "expenses": ("expenses",),
               "loan": ("payments", "loan_payments"), "bg": ("bg",), "p2": ("p2",), "other_out": ("other_out",), "govt": ("govt",),
               "received": ("received",), "pc": ("pc",)}

    async def rows(self, keys):
        """{section: rows} for the asked sections; a source shared by sections is read once."""
        loaders = sorted({name for key in keys for name in self.LOADERS[key]})
        found = await asyncio.gather(*(self.once(f"rows:{name}", getattr(self, name)) for name in loaders))
        out = {key: [] for key in keys}
        for group in found:
            for r in group:
                if r["head"] in out:
                    out[r["head"]].append(r)
        return out

    async def named(self, rows):
        """Party, site, bank and loan names; ids leave the answer."""
        bank = await self.bank()
        ids = lambda field: [r[field] for r in rows if r.get(field)]  # noqa: E731
        sites = {s["id"]: s.get("name") or "" async for s in db.sites.find({"company_id": self.cid}, {"_id": 0, "id": 1, "name": 1})}
        parties = {p["id"]: p async for p in db.parties.find({"company_id": self.cid, "id": {"$in": list(set(ids("party_id")))}},
                                                             {"_id": 0, "id": 1, "name": 1, "gstin": 1})} if ids("party_id") else {}
        loans = {x["id"]: x async for x in db.loans_v2.find({"company_id": self.cid, "id": {"$in": list(set(ids("loan_id")))}},
                                                            {"_id": 0, "id": 1, "loan_no": 1, "lender_name": 1})} if ids("loan_id") else {}
        for r in rows:
            party, loan, account = parties.get(r.pop("party_id", None)) or {}, loans.get(r.pop("loan_id", None)) or {}, bank["accounts"].get(r.pop("bank_id", None))
            r["party"] = r.pop("name", "") or party.get("name") or loan.get("lender_name") or ""
            r["gstin"] = party.get("gstin") or ""
            r["site"] = sites.get(r.pop("site_id", None), "")
            r["ref"] = r["ref"] or loan.get("loan_no") or ""
            r["bank"] = " ".join(x for x in (account.get("bank_name"), (account.get("account_no") or "")[-4:]) if x) if account else r.pop("wallet", "") or ""
            for field in ("wallet", "head", "audit", "from_payment"):
                r.pop(field, None)
        rows.sort(key=lambda r: (r["date"], r["ref"], r["id"] or ""))
        return rows

    async def bank_check(self):
        """Bank entries read by Audit against the Bank Book's own totals (two separate calculations)."""
        bank = await self.bank()
        book = await (_compute_bank_book(self.cid, None, self.start, self.end, site_ids=self.sites) if self.sites
                      else bank_book(self.cid, None, self.start, self.end))
        book_net = money(sum(b["total_credit"] - b["total_debit"] for b in book["banks"]))
        audit_net = money(bank["received"] - bank["paid"])
        return {"matches": abs(book_net - audit_net) < 0.01, "book_net": book_net, "audit_net": audit_net, "paid": bank["paid"], "received": bank["received"]}


def tally(key, rows):
    kinds, modes = {}, {}
    for r in rows:
        k = kinds.setdefault(r["kind"] or "—", [0, 0.0])
        k[0], k[1] = k[0] + 1, k[1] + r["amount"]
        modes[r["mode"] or "—"] = modes.get(r["mode"] or "—", 0.0) + r["amount"]
    return {"count": len(rows), "total": money(sum(r["amount"] for r in rows)),
            **{field: money(sum(r.get(field) or 0 for r in rows)) for field in EXTRAS.get(key, ())},
            "by_kind": sorted(({"kind": k, "count": n, "total": money(t)} for k, (n, t) in kinds.items()), key=lambda x: -abs(x["total"]))[:12],
            "by_mode": {k: money(v) for k, v in modes.items()}}


def split(rows):
    return [r for r in rows if r["audit"]], [r for r in rows if not r["audit"]]


async def overview(user, start, end, site_ids=None, with_rows=False):
    """Totals of every section; rows only for the export copy (In Audit rows, never the left-out ones)."""
    need(user, "view")
    book, left = Book(user, start, end, site_ids), sees_left_out(user) and not with_rows  # the export copy never carries left-out figures
    data, check = await asyncio.gather(book.rows(KEYS), book.bank_check())
    sections, total = [], {}
    for key, title, group, rule in SECTIONS:
        inside, outside = split(data[key])
        total[key] = tally(key, inside)
        if group == "left_only" and not left:
            continue
        section = {"key": key, "title": title, "group": group, "rule": rule, "columns": COLUMNS[key], "in": total[key]}
        if left:
            section["out"] = tally(key, outside)
        if with_rows:
            section["rows"] = await book.named(inside)
        sections.append(section)
    paid = [key for key, _, group, _ in SECTIONS if group == "paid"]
    mode = lambda name: money(sum(total[key]["by_mode"].get(name, 0) for key in paid))  # noqa: E731
    summary = {"paid": money(sum(total[key]["total"] for key in paid)), "paid_bank": mode(BANK), "paid_cash": mode(CASH), "paid_wallet": mode(WALLET),
               "received": money(total["govt"]["total"] + total["received"]["total"]), "govt_gross": total["govt"]["gross"], "govt_tds": total["govt"]["tds"],
               "govt_gst": total["govt"]["gst"], "govt_retention": total["govt"]["retention"], "govt_other": total["govt"]["other"],
               "bills": total["bills"]["total"], "bills_count": total["bills"]["count"], "bills_gst": total["bills"]["gst"],
               "interest": total["loan"]["interest"], "bg_gst": total["bg"]["gst"]}
    if not left:  # the Bank Book figures carry left-out bank entries; only the seal is shown to others
        check = {"matches": check["matches"]}
    return {"filters": {"date_from": start, "date_to": end, "site_ids": site_ids or []}, "sections": sections, "summary": summary, "bank_check": check,
            "rights": rights(user), "basis": BASIS, "generated_at": datetime.now(timezone.utc).isoformat()}


async def section_rows(user, key, part, start, end, site_ids=None):
    need(user, "view")
    meta = next((s for s in SECTIONS if s[0] == key), None)
    left = sees_left_out(user)
    if not meta or (meta[2] == "left_only" and not left):
        raise HTTPException(404, "This Audit section does not exist")
    if part not in ("in", "out"):
        raise HTTPException(400, "part must be in or out")
    if part == "out" and not left:
        raise HTTPException(403, "Only the Owner / Super Admin can see what was left out")
    book = Book(user, start, end, site_ids)
    rows = split((await book.rows([key]))[key])[0 if part == "in" else 1]
    return {"key": key, "part": part, "title": meta[1], "columns": COLUMNS[key], "totals": tally(key, rows), "rows": await book.named(rows)}
