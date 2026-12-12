"""Entry types added to Checking in Step 4 (P2, salary payment, loans, FD, BG, other income, transfers, stock, wallet, opening).

One registry feeds the Checking screen and the Control & Audit reports, so both always count the same entries.
Entries made before the day these types were switched on for a company are 'legacy' (Purani: check nahi hui)."""
import asyncio
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db
from checking_fdbg_view import day as _day, fd_bg_view, linked_fd_number

HEAVY = {"_id": 0, "page_session_id": 0}
STOCK_LABELS = {"grn": "GRN", "grn_receive": "GRN", "consumption": "Consumption", "issue": "Consumption", "transfer_out": "Stock transfer",
                "return_in": "Stock return", "adjustment": "Stock adjustment", "adjustment_in": "Stock adjustment", "adjustment_out": "Stock adjustment"}
# collection -> label, date, ref, amount, site field, party field, view permission, extra filter, parent (collection, key, ref field, party field)
TYPES = {
    "p2_deals": dict(label="P2 deal", date="deal_date", ref="deal_no", amount="bill_amount", site="office_site_id", party="counterparty_name", view="finance.p2.view"),
    "p2_receipts": dict(label="P2 collection", date="receipt_date", ref="receipt_no", amount="amount_received", site="site_id", view="finance.p2.view",
                        parent=("p2_deals", "p2_deal_id", "deal_no", "counterparty_name")),
    "salary_payments": dict(label="Salary payment", date="payment_date", ref="pay_no", amount="amount", party="staff_name", view="finance.salary.view"),
    "bill_withholding_remittances": dict(label="Individual TDS deposit", date="remittance_date", ref="bill_no", amount="amount", site="site_id",
                                         view="workflow.checking.view", filter={"status": {"$ne": "cancelled"}}),   # checked like its bill; a cancelled one leaves Checking
    "salary_tds_deposits": dict(label="Salary TDS deposit", date="deposit_date", ref="deposit_no", amount="amount", party="staff_summary", view="finance.salary.view"),
    "loan_disbursements_v2": dict(label="Loan drawdown", date="date", ref="reference", amount="amount", view="finance.loan.view",
                                  parent=("loans_v2", "loan_id", "loan_no", "lender_name")),
    "loan_payments_v2": dict(label="Loan repayment", date="date", ref=None, amount="amount_total", view="finance.loan.view",
                             parent=("loans_v2", "loan_id", "loan_no", "lender_name")),
    "loan_rate_events": dict(label="Loan rate change", date="effective_date", ref=None, amount=None, view="finance.loan.view",
                             parent=("loans_v2", "loan_id", "loan_no", "lender_name")),
    "fd_master": dict(label="FD", date="start_date", ref="fd_number", amount="principal_amount", site="site_id", party="bank_name", view="finance.fd_bg.view"),
    "fd_cash_movements": dict(label="FD close / release", date="movement_date", ref="fd_number", amount="amount", site="site_id", view="finance.fd_bg.view"),
    "bg_master": dict(label="BG", date="issue_date", ref="bg_number", amount="bg_amount", site="site_id", party="beneficiary_name", view="finance.fd_bg.view"),
    "bg_charges": dict(label="BG charge", date="charge_date", ref="bg_number", amount="total_amount", site="site_id", view="finance.fd_bg.view"),
    "fd_bg_deleted": dict(label="FD / BG delete", date="delete_date", ref="ref", amount="amount", site="site_id", party="party_name", view="finance.fd_bg.view"),
    "other_income": dict(label="Other income", date="income_date", ref="entry_no", amount="total_amount", site="site_id", party="received_from", view="workflow.checking.view"),   # Pocket 4: the Checking right alone lets a checker see (read-only) and check it
    "site_transfers_v2": dict(label="Site transfer", date="transfer_date", ref="transfer_no", amount="total_amount", site="source_site_id",
                              party="destination_site_name", view="operations.site_transfer.view"),
    "stock_transactions": dict(label="Stock entry", date="txn_date", ref="txn_no", amount="total_amount", site="site_id", view="operations.inventory.view",
                               filter={"source_bill_id": None, "source_challan_id": None, "source_stock_count_id": None, "txn_type": {"$nin": ["bill_receive", "transfer_in", "opening_stock"]}}),
    "stock_counts": dict(label="Stock count", date="count_date", ref="count_no", amount="total_variance_value", site="site_id", view="operations.stock_count.view"),
    "roznamcha_entries": dict(label="Wallet top-up / transfer", date="entry_date", ref="entry_no", amount="amount", site="site_id", party="wallet_name",
                              view="finance.roznamcha.view", filter={"source_module": None, "sub_type": {"$nin": ["EXPENSE", "EXPENSE_REVERSAL"]}}),
    # Phase 2.8 (owner 2026-12-07 §8 W): wallet category kharch (no party; a party spend is checked as its Payment) is checked only here.
    # every = every waiting one shows (no 'purani' cut); control = False: the control reports already read it as Roznamcha.
    "roznamcha_expenses": dict(label="Wallet kharch", date="expense_date", ref="category", amount="amount", site="site_id", party="paid_to",
                               view="finance.roznamcha.view", filter={"party_id": {"$in": [None, ""]}}, every=True, control=False),
    "pc_entries": dict(label="PC", date="pc_date", ref="pc_no", amount="amount", site="site_id", party="officer_name", view="finance.pc.approve"),
    "labour_register": dict(label="Labour Register", date="entry_date", ref="entry_no", amount="total_amount", site="site_id", party="party_name",
                            view="workflow.checking.view", filter={"status": {"$ne": "cancelled"}}),
    "trip_register": dict(label="Trip", date="entry_date", ref="entry_no", amount="total_amount", site="site_id", party="party_name",
                          view="workflow.checking.view", filter={"status": {"$ne": "cancelled"}}),
    "kiraya_register": dict(label="Kiraya", date="entry_date", ref="entry_no", amount="total_amount", site="site_id", party="party_name",
                            view="workflow.checking.view", filter={"status": {"$ne": "cancelled"}}),
    "opening_balances": dict(label="Opening balance", date="effective_date", ref="reference", amount="amount", site="site_id", party="entity_name",
                             view="masters.opening_balance.view"),
    # Company Drive files share the file register with entry photos: strict = only drive rows, only the folders this person may open.
    "uploaded_files": dict(label="Drive file", date="upload_date", ref="original_name", amount=None, site="site_id", party="folder_path",
                           view="operations.drive.view", filter={"module": "drive"}, strict=True),
}
PRIVATE = ("storage_path", "thumb_path", "sha256", "path", "driver", "filename")
DRIVE_FIELDS = (("original_name", "File ka naam"), ("kind", "File type"), ("folder_path", "Folder"), ("uploaded_by_name", "Kisne daali"),
                ("upload_date", "Kab daali"), ("size", "Size (bytes)"))
LINKS = {"site_transfers_v2": "transfer", "opening_balances": "opening"}


def can(user, key):
    if key.startswith("operations.drive."):  # everyone may see the Drive itself; its files reach Checking only with the Drive View tick in Role Access
        return bool(user.get("is_owner") or user.get("is_super_admin") or user.get("drive_view_ticked"))
    if key.startswith("finance.pc."):  # owner rule: PC is seen / checked only with an explicit right, never through a legacy role
        return bool(user.get("is_owner") or user.get("is_super_admin") or key in (user.get("permission_keys") or []))
    return bool(user.get("is_owner") or user.get("is_admin") or user.get("is_super_admin") or user.get("legacy_access", True)
                or key in (user.get("permission_keys") or []))


def allowed(user, wanted=None):
    return [t for t in TYPES if (not wanted or t in wanted) and can(user, TYPES[t]["view"])]


def own_scope(user, kind):
    """Extra filter of a strict type: its own rows, and only the Drive folders this person may open."""
    if not TYPES[kind].get("strict"):
        return {}
    from drive_service import closed_sections
    closed = closed_sections(user)
    return {**TYPES[kind]["filter"], **({"entity_id": {"$nin": closed}} if closed else {})}


def slim(kind, doc):
    """Storage addresses never travel to the browser."""
    return {k: v for k, v in doc.items() if k not in PRIVATE} if TYPES[kind].get("strict") else doc


def sites_of(user):
    ids = user.get("assigned_site_ids") or []
    return ids if ids and not (user.get("is_owner") or user.get("is_admin")) else None


NEW_COMPANY_FROM = "2026-12-10"


async def go_live(company_id):
    """The moment the new types reached Checking for this company; stamped once, on first use."""
    now = datetime.now(timezone.utc).isoformat()
    # Already stamped (every use after the first): one plain read. The stamping write below runs only when no row exists yet.
    known = await db.checking_settings.find_one({"company_id": company_id}, {"_id": 0, "new_types_from": 1})
    if known is not None:
        return known.get("new_types_from") or now
    born = ((await db.companies.find_one({"id": company_id}, {"_id": 0, "created_at": 1})) or {}).get("created_at") or ""
    born = born.isoformat() if hasattr(born, "isoformat") else str(born)
    start = born if NEW_COMPANY_FROM <= born < now else now   # R-BUG-226: a company that joins now has no legacy: its first entries wait for Checking
    row = await db.checking_settings.find_one_and_update({"company_id": company_id}, {"$setOnInsert": {"company_id": company_id, "new_types_from": start}},
                                                         upsert=True, return_document=True, projection={"_id": 0})
    return (row or {}).get("new_types_from") or now


def state(doc, live):
    """checked / rejected / flagged / unchecked, or legacy for an entry older than go-live that nobody has checked."""
    status = doc.get("checked_status") or "unchecked"
    return "legacy" if status == "unchecked" and (doc.get("created_at") or "") < live else status


def label_of(kind, doc):
    if kind == "stock_transactions":
        return STOCK_LABELS.get(doc.get("txn_type"), "Stock entry")
    if kind == "roznamcha_entries":
        return "Wallet transfer" if doc.get("transfer_id") or doc.get("sub_type") == "WALLET_TRANSFER" else "Wallet top-up" if doc.get("entry_type") == "CREDIT" else "Wallet entry"
    if kind == "roznamcha_expenses" and doc.get("reverses_expense_id"):
        return "Wallet kharch reverse"
    if kind == "fd_cash_movements" and "reversal" in (doc.get("movement_type") or ""):
        return "FD release reversal"
    if kind == "bg_master" and doc.get("status") == "CLOSED":
        return "BG close"
    if kind == "fd_bg_deleted":
        return doc.get("entry_label") or "FD / BG delete"
    if kind == "p2_deals" and doc.get("status") == "CANCELLED":
        return "P2 deal cancel"
    if kind == "p2_receipts" and doc.get("reverses_receipt_id"):
        return "P2 collection cancel"
    if kind == "salary_tds_deposits" and doc.get("reverses_deposit_id"):
        return "Salary TDS deposit cancel"
    return TYPES[kind]["label"]


async def fetch(user, kind, site_ids=None, extra=None, limit=5000):
    cfg, scope = TYPES[kind], sites_of(user)
    wanted = [s for s in (site_ids or []) if not scope or s in scope] or scope
    if wanted and not cfg.get("site"):
        return []
    query = {"company_id": user["company_id"], "is_deleted": {"$ne": True}, **(cfg.get("filter") or {}), **own_scope(user, kind), **(extra or {})}
    if wanted:
        query[cfg["site"]] = {"$in": wanted}
    return await db[kind].find(query, HEAVY).sort("created_at", -1).to_list(limit)


async def decorate(company_id, kind, docs):
    """Adds the common face of an entry: _label, _ref, _amount, _date, site/party/operator names."""
    cfg = TYPES[kind]
    parent = cfg.get("parent")
    parents = {}
    if parent and docs:
        ids = list({d.get(parent[1]) for d in docs if d.get(parent[1])})
        parents = {p["id"]: p for p in await db[parent[0]].find({"company_id": company_id, "id": {"$in": ids}}, {"_id": 0, "id": 1, parent[2]: 1, parent[3]: 1, "site_id": 1}).to_list(len(ids) or 1)}
    site_ids = list({d.get(cfg.get("site") or "site_id") for d in docs} - {None})
    user_ids = list(({d.get("created_by") for d in docs} | {d.get("flagged_by") for d in docs if d.get("checked_status") == "flagged"}) - {None})

    async def none():
        return []
    # The two name lists do not depend on each other: read together.
    site_rows, user_rows = await asyncio.gather(
        db.sites.find({"company_id": company_id, "id": {"$in": site_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(2000) if site_ids else none(),
        db.users.find({"id": {"$in": user_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(2000) if user_ids else none())
    sites = {s["id"]: s["name"] for s in site_rows}
    users = {u["id"]: u["name"] for u in user_rows}
    for d in docs:
        up = parents.get(d.get(parent[1])) if parent else None
        own_ref = d.get(cfg["ref"]) if cfg.get("ref") else None
        d["_module"], d["_generic"], d["_label"] = kind, True, label_of(kind, d)
        d["_ref"] = " · ".join(str(x) for x in ((up or {}).get(parent[2]) if parent else None, own_ref) if x) or cfg["label"]
        d["_amount"] = float(d.get(cfg["amount"]) or 0) if cfg.get("amount") else 0.0
        d["_date"] = d.get(cfg["date"])
        d["_site_id"] = d.get(cfg.get("site") or "site_id")
        d["site_name"] = d.get("site_name") or sites.get(d["_site_id"])
        d["party_name"] = (d.get(cfg["party"]) if cfg.get("party") else None) or ((up or {}).get(parent[3]) if parent else None) or d.get("party_name")
        d["operator_name"] = users.get(d.get("created_by")) or d.get("created_by_name") or ""
        if d.get("checked_status") == "flagged" and d.get("flagged_by"):
            d["flagged_by_name"] = d.get("flagged_by_name") or users.get(d["flagged_by"]) or ""
    return docs


async def pending(user, wanted=None, legacy=False):
    """New-type entries waiting for the checker (or the legacy ones when asked), plus counts per type."""
    live = await go_live(user["company_id"])

    async def one(kind):
        docs = await fetch(user, kind, extra={"checked_status": {"$in": ["unchecked", "flagged", None]}})
        since = "" if TYPES[kind].get("every") else live
        old = [d for d in docs if state(d, since) == "legacy"]
        rows = old if legacy else [d for d in docs if state(d, since) in ("unchecked", "flagged")]
        for d in rows:
            d["_legacy"] = legacy
            d["checked_status"] = d.get("checked_status") or "unchecked"
        return len(old), [slim(kind, d) for d in await decorate(user["company_id"], kind, rows[:200])]

    # Entry types are independent: read side by side, joined in the same type order as before.
    out, legacy_total = [], 0
    for count, rows in await asyncio.gather(*(one(kind) for kind in allowed(user, wanted))):
        legacy_total += count
        out += rows
    return out, legacy_total


async def load(user, kind, entry_id):
    """One entry of a new type, with the checker's permission and site checked."""
    if kind not in TYPES:
        return None
    if not can(user, TYPES[kind]["view"]):
        raise HTTPException(403, f"You do not have permission to check {TYPES[kind]['label']} entries")
    strict = {"is_deleted": {"$ne": True}, **own_scope(user, kind)} if TYPES[kind].get("strict") else {}
    # a row the Checking list leaves out (a bill / challan stock receipt, a wallet spend leg, ...) is not checked on its own
    doc = await db[kind].find_one({"$and": [{"id": entry_id, "company_id": user["company_id"], **strict}, TYPES[kind].get("filter") or {}]}, HEAVY)
    if not doc:
        raise HTTPException(404, "Entry not found")
    scope, site = sites_of(user), doc.get(TYPES[kind].get("site") or "site_id")
    if scope and site not in scope:
        raise HTTPException(403, "You don't have access to this site")
    return doc


HIDDEN = {"sc_record", "id", "company_id", "created_by", "updated_by", "checked_by", "flagged_by", "opened_by", "open_count", "first_opened_at", "is_deleted",
          "financial_contract_version", "attachments", "attachment", "items", "line_items", "receipts", "returns", "project_id", "flag_kind", "flagged_by_name"}


def words(key):
    return key.replace("_id", "").replace("_", " ").strip().capitalize()


def register_lines(doc):
    """Labour Register: haazri and kaam lines in the checker's columns; the side that makes the amount is marked."""
    def mark(side, line=None):
        if doc.get("fixed_deal"):
            return " · sirf record (Fixed deal: rakam kist ke bill se)"
        if doc.get("charge_on") == "both":     # theka entry: every line with a theka rate makes money
            line = line or {}
            if not line.get("sc_line_id"):
                return " · sirf record (subcontract me rate nahi)"
            return " · sirf record (subcontract ka rate baad me shuru)" if line.get("sc_rate_later") else " · subcontract ka rate"
        return " · rakam isi par" if doc.get("charge_on") == side else " · sirf record"
    return ([{"item_name": f"Haazri: {li.get('item_name')} ({li.get('day_label')}){mark('attendance', li)}", "quantity": li.get("count"),
              "unit": "din", "rate": li.get("rate"), "amount": li.get("amount")} for li in doc.get("attendance") or []]
            + [{"item_name": f"Kaam: {li.get('item_name')}{mark('work', li)}", "quantity": li.get("quantity"), "unit": li.get("unit"),
                "rate": li.get("rate"), "amount": li.get("amount")} for li in doc.get("work") or []]
            # R-BUG-365: Trip / Kiraya service lines (their saved rate and matra), so the checker sees what makes the charge
            + [{"item_name": li.get("item_name"), "quantity": li.get("quantity"), "unit": li.get("unit"), "rate": li.get("rate"), "amount": li.get("amount")}
               for li in doc.get("lines") or [] if isinstance(li, dict)])


def salary_tds_lines(doc):
    """Salary TDS deposit: one line per staff slip, in the checker's columns."""
    from salary_tds import month_label
    return [{"item_name": f"{li.get('staff_name')} · {month_label(li['month'])}", "quantity": 1, "unit": "slip", "rate": li.get("amount"), "amount": li.get("amount")}
            for li in doc.get("lines") or []]


DELETED_FD = (("fd_number", "FD number"), ("bank_name", "Bank"), ("principal_amount", "Principal"), ("funding_basis", "Funding basis"),
              ("start_date", "Start date"), ("maturity_date", "Maturity date"), ("interest_rate", "Interest rate %"), ("notes", "Notes"))
DELETED_BG = (("bg_number", "BG number"), ("bank_name", "Bank"), ("bg_amount", "BG amount"), ("beneficiary_name", "Beneficiary"), ("purpose_name", "Purpose"),
              ("purpose_note", "Purpose note"), ("issue_date", "Issue date"), ("expiry_date", "Expiry date"), ("lien_amount", "FD lien amount"), ("notes", "Notes"))


async def deleted_fields(doc):
    """An FD / BG delete in the checker's words: what was deleted, why, by whom, and the record as it was."""
    record = doc.get("record") or {}
    rows = [("What", doc.get("entry_label")), ("Site", doc.get("site_name") or record.get("site_name")), ("Delete date", _day(doc.get("delete_date"))),
            ("Reason", doc.get("delete_reason")), ("Deleted by", doc.get("deleted_by_name"))]
    for key, label in DELETED_FD if doc.get("source") == "fd_master" else DELETED_BG:
        value = record.get(key)
        if key == "funding_basis":
            value = {"record_only": "Record only", "funded": "Funded", "opening_balance": "Opening balance"}.get(value, value)
        rows.append((label, _day(value) if key.endswith("_date") else value))
    if doc.get("source") == "bg_master" and record.get("linked_fd_id"):
        rows.append(("Linked FD", await linked_fd_number(doc["company_id"], record["linked_fd_id"])))
    return [{"label": label, "value": value} for label, value in rows if value not in ("", None)]


async def detail(user, kind, entry_id):
    """Everything saved on the entry, in plain rows, for the checker's window."""
    doc = await load(user, kind, entry_id)
    (doc,) = await decorate(user["company_id"], kind, [doc])
    plain = [k for k, v in doc.items()
             if not k.startswith("_") and k not in HIDDEN and not k.endswith("_id") and isinstance(v, (str, int, float, bool)) and v not in ("", None)]
    fields, more = [{"label": words(k), "value": "Haazri + kaam (subcontract)" if k == "charge_on" and doc[k] == "both" else doc[k]} for k in plain], []
    if kind == "fd_bg_deleted":
        fields = await deleted_fields(doc)
    if kind in ("fd_master", "bg_master"):
        fields, more = await fd_bg_view(kind, doc, plain, words)
    if kind == "salary_payments":
        from party_banks import payout_rows
        fields += await payout_rows(db, user["company_id"], doc, doc.get("staff_party_id"))
    if TYPES[kind].get("strict"):
        fields = [{"label": label, "value": doc[key]} for key, label in DRIVE_FIELDS if doc.get(key) not in ("", None)]
        doc = slim(kind, doc)
    lines = doc.get("line_items") or doc.get("items") or (salary_tds_lines(doc) if kind == "salary_tds_deposits" else register_lines(doc))
    files = doc.get("attachments") or ([doc["attachment"]] if doc.get("attachment") else [])
    return {"entry": {k: v for k, v in doc.items() if k not in ("line_items", "items", "receipts", "returns", "lines")}, "fields": fields, "more": more,
            "lines": [li for li in lines if isinstance(li, dict)][:200], "attachments": files}


async def control_docs(user, start, end, site_ids):
    """(kind, doc) of every new-type entry that belongs to the control population: legacy entries are left out."""
    live = await go_live(user["company_id"])

    async def one(kind):
        field = TYPES[kind]["date"]
        extra = {field: {"$lte": end, **({"$gte": start} if start else {})}} if end else {}
        docs = [d for d in await fetch(user, kind, site_ids, extra, limit=100000) if state(d, live) != "legacy"]
        return [(kind, d) for d in await decorate(user["company_id"], kind, docs)]

    # Entry types are independent: read side by side, joined in the same type order as before.
    kinds = [kind for kind in allowed(user) if TYPES[kind].get("control", True)]
    return [pair for pairs in await asyncio.gather(*(one(kind) for kind in kinds)) for pair in pairs]
