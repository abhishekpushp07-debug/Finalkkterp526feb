"""Readable Excel of every company entry (live data or any backup): one sheet per module, names instead of ids, IST dates,
₹ amounts, line items on their own sheets. Secrets (passwords, PINs, tokens, hashes) are never written."""
import io
import re
from datetime import date, datetime, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

import xlsxwriter
from xlsxwriter.worksheet import Worksheet

IST = ZoneInfo("Asia/Kolkata")
SKIP = {"business_commands", "daily_summary", "number_series", "business_read_versions", "report_versions", "permissions",
        "role_has_permissions", "user_has_roles", "user_has_direct_permissions", "companies", "perf_guard_docs", "user_pins"}
SHEETS = [
    ("bills", "Bills"), ("challans", "Challans"), ("payments", "Payments"), ("govt_receipts", "Govt Receipts"),
    ("govt_receipt_events", "Govt Receipt Events"), ("other_income", "Other Income"), ("expenses", "Expenses"),
    ("roznamcha_entries", "Wallet Entries"), ("roznamcha_expenses", "Roznamcha Expenses"), ("roznamcha_wallets", "Cash Wallets"),
    ("staff_advances", "Staff Advances"), ("staff_advance_settlements", "Advance Settlements"),
    ("stock_transactions", "Stock Movements"), ("inventory_stock", "Stock On Hand"), ("stock_counts", "Stock Counts"),
    ("salary_staff", "Salary Staff"), ("salary_slips", "Salary Slips"), ("salary_payments", "Salary Payments"),
    ("loans_v2", "Loans"), ("loan_disbursements_v2", "Loan Drawdowns"), ("loan_payments_v2", "Loan Repayments"),
    ("loan_rate_events", "Loan Rate Changes"), ("loan_schedule_v2", "Loan Interest Periods"),
    ("fd_master", "Fixed Deposits"), ("fd_income", "FD Interest"), ("bg_master", "Bank Guarantees"),
    ("p2_deals", "P2 Deals"), ("p2_receipts", "P2 Receipts"), ("p2_expenses", "P2 Expenses"),
    ("site_transfers_v2", "Site Transfers"), ("wp_site_config", "Work Programme"), ("wp_stage", "WP Stages"),
    ("wp_stage_plan_monthly", "WP Monthly Plan"), ("wp_stage_achieved_monthly", "WP Monthly Achieved"),
    ("wp_stage_material_plan", "WP Stage Materials"), ("wp_stage_material_exec", "WP Material Executed"),
    ("sites", "Sites"), ("projects", "Projects"), ("parties", "Parties"), ("items", "Items"), ("bank_accounts", "Bank Accounts"),
    ("units", "Units"), ("opening_balances", "Opening Balances"), ("party_types", "Party Types"), ("payment_types", "Payment Types"),
    ("bill_types", "Bill Types"), ("designations", "Designations"), ("users", "Team"), ("roles", "Roles"), ("audit_logs", "History"),
]
NAMED = {"sites": "name", "projects": "name", "parties": "name", "items": "name", "bank_accounts": "account_name", "salary_staff": "name",
         "roznamcha_wallets": "name", "loans_v2": "loan_no", "users": "name", "wp_stage": "stage_name", "units": "name",
         "bills": "bill_no", "payments": "payment_no", "govt_receipts": "receipt_no", "challans": "challan_no", "p2_deals": "deal_no",
         "designations": "name", "fd_master": "fd_no", "bg_master": "bg_no"}
SECRET = re.compile(r"(password|passwd|(^|_)hash$|^hash|token|secret|(^|_)pin($|_)|otp|salt)", re.I)
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
ACRONYMS = {"gst": "GST", "tds": "TDS", "upi": "UPI", "id": "ID", "no": "No.", "fd": "FD", "bg": "BG", "p2": "P2", "wp": "WP", "ifsc": "IFSC",
            "pan": "PAN", "hsn": "HSN", "grn": "GRN", "qty": "Qty", "amt": "Amount", "pct": "%", "uom": "Unit"}
MAX_ROWS = 1_000_000


@lru_cache(maxsize=8192)
def secret(key):
    return bool(SECRET.search(key))


class SparseSheet(Worksheet):
    """Same XML as xlsxwriter 3.2.9, but a row's cells are visited by their own keys, not by every column of a wide sheet."""

    def _calculate_spans(self):
        spans, span_min, span_max = {}, None, None
        for row_num in range(self.dim_rowmin, self.dim_rowmax + 1):
            cols = [c for c in self.table.get(row_num, ()) if self.dim_colmin <= c <= self.dim_colmax]
            cols += [c for c in self.comments.get(row_num, ()) if self.dim_colmin <= c <= self.dim_colmax]
            if cols:
                low, high = min(cols), max(cols)
                if span_min is None:
                    span_min, span_max = low, high
                else:
                    span_min, span_max = min(span_min, low), max(span_max, high)
            if (((row_num + 1) % 16 == 0) or row_num == self.dim_rowmax) and span_min is not None:
                spans[int(row_num / 16)] = f"{span_min + 1}:{span_max + 1}"
                span_min = None
        self.row_spans = spans

    def _write_rows(self):
        self._calculate_spans()
        for row_num in range(self.dim_rowmin, self.dim_rowmax + 1):
            if row_num in self.set_rows or row_num in self.comments or self.table[row_num]:
                span = self.row_spans.get(int(row_num / 16))
                if self.table[row_num]:
                    if row_num not in self.set_rows:
                        self._write_row(row_num, span)
                    else:
                        self._write_row(row_num, span, self.set_rows[row_num])
                    cells = self.table[row_num]
                    for col_num in sorted(c for c in cells if self.dim_colmin <= c <= self.dim_colmax):
                        self._write_cell(row_num, col_num, cells[col_num])
                    self._xml_end_tag("row")
                else:
                    self._write_empty_row(row_num, span, self.set_rows[row_num])


SHEET_CLASS = SparseSheet if xlsxwriter.__version__ == "3.2.9" else None   # checked byte-for-byte on this version only


@lru_cache(maxsize=16384)
def header(key):
    words = [w for w in re.split(r"[_\.]+", key) if w]
    return " ".join(ACRONYMS.get(w.lower(), w.capitalize()) for w in words) or key


def names_from(docs):
    names = {}
    for collection, field in NAMED.items():
        for d in docs.get(collection, []):
            label = d.get(field) or d.get("name")
            if d.get("id") and label:
                names[d["id"]] = str(label)
    return names


def cell(value, names, key):
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, datetime):
        return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).astimezone(IST).replace(tzinfo=None)
    if isinstance(value, str):
        if key.endswith("_id") or key in ("created_by", "updated_by", "approved_by", "checked_by"):
            return names.get(value, value)
        if DAY.match(value):
            try:
                return date.fromisoformat(value)
            except ValueError:
                return value
        if STAMP.match(value):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(IST).replace(tzinfo=None)
            except ValueError:
                return value
        return value
    if isinstance(value, (int, float)) or value is None:
        return value
    if isinstance(value, list):
        return ", ".join(str(names.get(v, v)) if not isinstance(v, (dict, list)) else "…" for v in value)
    text = str(value)
    return text if len(text) <= 300 else text[:297] + "…"


def flatten(doc, names):
    row, children = {}, {}
    for key, value in doc.items():
        if key in ("_id", "company_id") or secret(key):
            continue
        if isinstance(value, dict):
            for sub, v in value.items():
                if not secret(sub) and not isinstance(v, (dict, list)):
                    row[f"{key}.{sub}"] = cell(v, names, sub)
        elif isinstance(value, list) and value and all(isinstance(v, dict) for v in value):
            children[key] = value
        else:
            row[key] = cell(value, names, key)
    return row, children


PRIMARY_REFS = ("site_id", "from_site_id", "to_site_id", "project_id", "party_id", "lender_party_id", "supplier_id", "staff_id", "item_id",
                "bank_account_id", "wallet_id", "loan_id", "wp_stage_id", "stage_id")


def ordered_columns(rows):
    seen = {}
    for r in rows:
        for k in r:
            seen.setdefault(k, None)
    cols = list(seen)
    primary = [c for c in PRIMARY_REFS if c in seen]
    refs = [c for c in cols if c.endswith("_id") and c not in primary]
    plain = [c for c in cols if c not in refs and c not in primary and c != "id"]
    return plain[:2] + primary + plain[2:] + refs + (["id"] if "id" in seen else [])


@lru_cache(maxsize=16384)
def label_of(key):
    if key == "id":
        return "Record ID"
    if key.endswith("_id"):
        return header(key[:-3])
    return header(key)


# ── History: one short line per change (when, who, what changed), not one column per field ever changed ──
HISTORY = ["when", "who", "action", "module", "entry", "site", "what_changed", "ip_address", "entry_record_id", "id"]
HISTORY_LABELS = {"ip_address": "IP Address", "entry_record_id": "Entry Record ID", "id": "Change ID"}
ACTIONS = {"create": "Created", "created": "Created", "update": "Updated", "updated": "Updated", "delete": "Deleted", "deleted": "Deleted"}
TITLES = dict(SHEETS)
QUIET = {"id", "company_id", "updated_at", "updated_by", "revision", "access_revision", "first_opened_at", "open_count", "opened_by", "page_session_id"}
REF = ("bill_no", "payment_no", "challan_no", "receipt_no", "expense_no", "advance_no", "entry_no", "loan_no", "transfer_no", "deal_no", "fd_no", "bg_no",
       "count_no", "slip_no", "original_name", "name", "staff_name", "reference", "purpose", "phone")
LONGEST = 1500   # a History cell stays light; the app's History screen keeps the whole change


def short(value, names, key):
    if value is None or value == "":
        return "—"
    if isinstance(value, list):
        if value and all(isinstance(v, dict) for v in value):
            return f"{len(value)} lines"
        text = ", ".join(str(names.get(v, v)) for v in value if not isinstance(v, (dict, list))) or "—"
    elif isinstance(value, dict):
        return "…"
    elif isinstance(value, str) and value in names:
        text = names[value]
    else:
        v = cell(value, names, key)
        if isinstance(v, datetime):
            text = v.strftime("%d-%b-%Y %H:%M")
        elif isinstance(v, date):
            text = v.strftime("%d-%b-%Y")
        elif isinstance(v, float):
            text = f"{v:,.2f}"
        else:
            text = str(v)
    return text if len(text) <= 120 else text[:117] + "…"


def change_pairs(doc):
    """(field, old, new) of one change, in the order saved; a one-sided change (new / deleted entry) has the other side missing."""
    if isinstance(doc.get("changed_fields"), dict):
        return [(f, *((c.get("old"), c.get("new")) if isinstance(c, dict) else ("[hidden]", "[hidden]"))) for f, c in doc["changed_fields"].items()]
    if isinstance(doc.get("changes"), dict):
        return [(f, *((c.get("before"), c.get("after")) if isinstance(c, dict) else ("[hidden]", "[hidden]"))) for f, c in doc["changes"].items()]
    before, after = doc.get("before_data"), doc.get("after_data")
    before, after = before if isinstance(before, dict) else {}, after if isinstance(after, dict) else {}
    return [(f, before.get(f), after.get(f)) for f in dict.fromkeys([*before, *after]) if before.get(f) != after.get(f)]


def what_changed(doc, names):
    one_sided = doc.get("action") in ("created", "create", "deleted", "delete") or not any(
        doc.get(k) for k in ("old_values", "before_data", "changes", "changed_fields"))
    pairs, parts = change_pairs(doc), []
    for field, old, new in pairs:
        if field in QUIET or field.split(".")[0] in QUIET or secret(field):
            continue
        name = label_of(field) if "." not in field else header(field)
        if one_sided:
            parts.append(f"{name}: {short(new if new is not None else old, names, field)}")
        else:
            parts.append(f"{name}: {short(old, names, field)} → {short(new, names, field)}")
    if pairs and not parts:
        return "Only time stamp / counter changed"
    parts = [p if len(p) <= LONGEST else p[:LONGEST - 1] + "…" for p in parts]
    kept, size = [], 0
    for part in parts:
        if kept and size + len(part) + 2 > LONGEST:
            return "; ".join(kept) + f"; … +{len(parts) - len(kept)} more"
        kept.append(part)
        size += len(part) + 2
    return "; ".join(kept)


def module_title(module, seen=()):
    """bills / bill / party: one name per module, the sheet's own title where the module has a sheet."""
    keys = [k for k in (module, f"{module}s", f"{module[:-1]}ies" if module.endswith("y") else None, f"{module}_v2", f"{module}s_v2") if k]
    for key in keys:
        if key in TITLES:
            return TITLES[key]
    return header(next((k for k in keys[1:] if k in seen), module))


LABEL_FIELDS = ("name", "title", "stage_name", "work_name", "original_name", *(f for f in REF if f.endswith("_no")))


def history_names(docs, names):
    """For History only: also names / numbers of lists without their own name rule (client companies, transfers, …)."""
    extra = {}
    for rows in docs.values():
        for d in rows:
            label = next((d[f] for f in LABEL_FIELDS if isinstance(d.get(f), str) and d[f]), None)
            if label and isinstance(d.get("id"), str):
                extra.setdefault(d["id"], label)
    return {**extra, **names}


def entry_of(doc, names, record):
    if record in names:
        return names[record]
    for side in ("new_values", "after_data", "old_values", "before_data"):
        values = doc.get(side)
        if isinstance(values, dict):
            for f in REF:
                if values.get(f) and not secret(f):
                    return str(values[f])
    return ""


def module_of(d):
    return d.get("module_name") or d.get("collection") or d.get("entity_type") or d.get("module") or ""


def history_rows(logs, names):
    rows, seen = [], {module_of(d) for d in logs}
    for d in logs:
        module = module_of(d)
        record = d.get("record_id") or d.get("entity_id") or ""
        data = next((v for v in (d.get("new_values"), d.get("after_data"), d.get("old_values"), d.get("before_data")) if isinstance(v, dict)), {})
        site = d.get("site_id") or data.get("site_id")
        rows.append({"when": cell(d.get("created_at"), names, "created_at"), "who": d.get("user_name") or names.get(d.get("user_id"), d.get("user_id") or ""),
                     "action": ACTIONS.get(d.get("action"), header(d.get("action") or "")), "module": module_title(module, seen), "entry": entry_of(d, names, record),
                     "site": names.get(site, "") if site else "", "what_changed": what_changed(d, names), "ip_address": d.get("ip_address") or "",
                     "entry_record_id": record, "id": d.get("id") or ""})
    return rows


class Book:
    def __init__(self):
        self.buffer = io.BytesIO()
        self.wb = xlsxwriter.Workbook(self.buffer, {"in_memory": True, "strings_to_numbers": False, "strings_to_formulas": False,
                                                    "strings_to_urls": False})
        self.f_head = self.wb.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#0F766E", "border": 1, "border_color": "#0D9488",
                                          "text_wrap": True, "valign": "vcenter", "font_size": 10})
        self.f_date = self.wb.add_format({"num_format": "dd-mmm-yyyy"})
        self.f_stamp = self.wb.add_format({"num_format": "dd-mmm-yyyy hh:mm"})
        self.f_money = self.wb.add_format({"num_format": "#,##0.00"})
        self.f_title = self.wb.add_format({"bold": True, "font_size": 16, "font_color": "#0F172A"})
        self.f_muted = self.wb.add_format({"font_color": "#64748B", "font_size": 10})
        self.f_bold = self.wb.add_format({"bold": True})
        self.names_used = set()
        self.index = []

    def sheet_name(self, title):
        base = re.sub(r"[\[\]:*?/\\]", " ", title)[:31].strip() or "Sheet"
        name, n = base, 2
        while name.lower() in self.names_used:
            name = f"{base[:27]} ({n})"
            n += 1
        self.names_used.add(name.lower())
        return name

    def table(self, title, rows, columns=None, labels=None):
        if not rows:
            return
        cols = columns or ordered_columns(rows)
        for start in range(0, len(rows), MAX_ROWS):
            chunk = rows[start:start + MAX_ROWS]
            ws = self.wb.add_worksheet(self.sheet_name(title if not start else f"{title} {start // MAX_ROWS + 1}"), worksheet_class=SHEET_CLASS)
            self.index.append((ws.get_name(), len(chunk)))
            heads = [(labels or {}).get(c) or label_of(c) for c in cols]
            widths = [min(max(len(h) + 2, 10), 45) for h in heads]
            ws.set_row(0, 30)
            for ci, h in enumerate(heads):
                ws.write(0, ci, h, self.f_head)
            place = {c: ci for ci, c in enumerate(cols)}
            for ri, row in enumerate(chunk, start=1):
                for ci, c in sorted((place[k], k) for k in row):   # the row's own cells, in column order (same writes as before)
                    v = row[c]
                    if v is None or v == "":
                        continue
                    if isinstance(v, datetime):
                        ws.write_datetime(ri, ci, v, self.f_stamp)
                        widths[ci] = max(widths[ci], 17)
                    elif isinstance(v, date):
                        ws.write_datetime(ri, ci, datetime(v.year, v.month, v.day), self.f_date)
                        widths[ci] = max(widths[ci], 12)
                    elif isinstance(v, float):
                        ws.write_number(ri, ci, v, self.f_money)
                        widths[ci] = max(widths[ci], min(len(f"{v:,.2f}") + 2, 20))
                    elif isinstance(v, int):
                        ws.write_number(ri, ci, v)
                    else:
                        text = str(v)
                        ws.write_string(ri, ci, text)
                        widths[ci] = max(widths[ci], min(len(text) + 2, 45))
            for ci, w in enumerate(widths):
                ws.set_column(ci, ci, w)
            ws.freeze_panes(1, 0)
            ws.autofilter(0, 0, len(chunk), len(cols) - 1)


def build(docs, company, source_label):
    """docs: {collection: [raw documents]} for one company. Returns xlsx bytes."""
    names = names_from(docs)
    book = Book()
    cover = book.wb.add_worksheet(book.sheet_name("Read Me"))
    known = [c for c, _ in SHEETS]
    plan = [(c, t) for c, t in SHEETS if docs.get(c)] + [(c, header(c)) for c in sorted(docs) if c not in known and c not in SKIP and docs[c]]
    for collection, title in plan:
        if collection == "audit_logs":
            book.table(title, history_rows(docs[collection], history_names(docs, names)), HISTORY, HISTORY_LABELS)
            continue
        rows, child_rows = [], {}
        parent_field = NAMED.get(collection)
        for d in docs[collection]:
            row, children = flatten(d, names)
            rows.append(row)
            for field, items in children.items():
                parent = d.get(parent_field) or d.get("id")
                for i, item in enumerate(items, start=1):
                    child, _ = flatten(item, names)
                    child_rows.setdefault(field, []).append({"parent": parent, "line": i, **child})
        book.table(title, rows)
        for field, items in child_rows.items():
            book.table(f"{title} · {header(field)}", items)
    cover.set_column(0, 0, 34)
    cover.set_column(1, 1, 60)
    cover.write(0, 0, f"{company.get('name') or 'Company'} — all entries", book.f_title)
    cover.write(2, 0, "Company code", book.f_bold)
    cover.write(2, 1, company.get("code") or "")
    cover.write(3, 0, "Data", book.f_bold)
    cover.write(3, 1, source_label)
    cover.write(4, 0, "File made", book.f_bold)
    cover.write(4, 1, datetime.now(IST).strftime("%d %b %Y, %I:%M %p IST"))
    cover.write(5, 0, "How to read", book.f_bold)
    cover.write(5, 1, "One sheet per module. Amounts in ₹, dates in IST. Line items are on their own '· Items' sheets. "
                      "Record ID helps support find an entry. History: one line per change (when, who, what changed); a very long change "
                      "is cut, the app's History screen keeps all of it. Passwords and PINs are never included.")
    cover.write(7, 0, "Sheet", book.f_head)
    cover.write(7, 1, "Rows", book.f_head)
    for i, (sheet, count) in enumerate(book.index, start=8):
        cover.write_url(i, 0, f"internal:'{sheet}'!A1", string=sheet)
        cover.write_number(i, 1, count)
    book.wb.close()
    return book.buffer.getvalue()
