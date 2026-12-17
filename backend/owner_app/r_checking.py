"""Checking dashboard (/checking), to look at only: how many entries wait, of which type, and the list. Nothing is opened for review, passed or flagged from here."""
from . import kit
from .kit import F, b, cols, open_link

W = "money2"   # this screen writes money to the paisa (owner rule 2026-12-01)
PENDING = "/api/checking/pending"
LABELS = {"bills": "Bill", "challans": "Challan", "payments": "Payment", "expenses": "Expense", "govt_receipts": "Receipt", "uploaded_files": "Drive file"}
KINDS = {"payment_tds": "Payment + Individual TDS", "tds_only": "Only Individual TDS"}
VIEWS = [{"id": "all", "name": "All Pending"}, {"id": "flagged", "name": "2nd Opinion"}]
FOUND_IN = ("company_challan_no", "vehicle_no", "company_challan_nos", "system_challan_nos", "vehicle_nos", "reference_no", "receipt_no", "ra_bill_no", "cheque_no",
            "supplier_invoice_no", "advance_no")


def ref(e):
    return e.get("_ref") or e.get("bill_no") or e.get("challan_no") or e.get("payment_no") or e.get("expense_no") or e.get("receipt_no") or "-"


def amount(e):
    return e.get("_amount") if e.get("_generic") else e.get("grand_total") or e.get("total_amount") or e.get("amount") or e.get("net_amount") or 0


def found(e, word):
    """The website's own search box over the waiting list."""
    return (word in (e.get("_ref") or e.get("bill_no") or e.get("challan_no") or e.get("payment_no") or e.get("expense_no") or "").lower()
            or any(word in str(e.get(k) or "").lower() for k in FOUND_IN)
            or any(word in (e.get(k) or "").lower() for k in ("party_name", "site_name", "remarks", "flag_reason")))


def dated(e):   # R-BUG-480: the entry's own date in the website's order (an advance / expense / receipt / slip date too), the day only
    return (e.get("bill_date") or e.get("challan_date") or e.get("payment_date") or e.get("_date") or e.get("advance_date") or e.get("expense_date")
            or e.get("receipt_date") or e.get("salary_date") or e.get("created_at") or "")[:10]


def tds_text(e):
    kind = e.get("payment_kind") or "payment"
    if e.get("_module") != "payments" or kind == "payment":
        return ""
    value = float(e.get("tds_amount") or 0)
    return KINDS.get(kind, "Individual TDS") + (f" · Individual TDS {'-' if value < 0 else ''}₹{b.grouped(b.half_up(value))}" if kind == "payment_tds" else "")


def first_text(e):
    """Who sent it to 2nd Opinion, and whether he rejected or flagged it."""
    if e.get("checked_status") != "flagged":
        return ""
    who = e.get("flagged_by_name") or ""
    return f"{'Reject' if e.get('flag_kind') == 'reject' else 'Flag'}{' · ' + who if who else ''}: "


def line(e):
    extra = e.get("company_challan_no") or e.get("company_challan_nos")
    vehicle = e.get("vehicle_no") or e.get("vehicle_nos")
    remarks = e.get("remarks") or ""
    return {"type": e.get("_label") or LABELS.get(e.get("_module"), e.get("_module")), "status": "2nd Opinion Needed" if e.get("checked_status") == "flagged" else "Unchecked", "ref": ref(e),
            "challan": f"{extra}{' · Vehicle ' + str(vehicle) if vehicle else ''}" if extra else "", "party": e.get("party_name") or "", "site": e.get("site_name") or "",
            "by": e.get("operator_name") or "", "date": dated(e) or None, "amount": amount(e), "tds": tds_text(e),
            "note": (first_text(e) + e["flag_reason"]) if e.get("flag_reason") and e.get("checked_status") == "flagged" else e.get("flag_reason") or (f"{remarks[:60]}{'…' if len(remarks) > 60 else ''}" if remarks else "")}


async def checking(ask):
    legacy, module, word = bool(ask["legacy"]), ask["module"], (ask["q"] or "").strip()
    data = await ask.reader.get(PENDING, {"include_legacy": "true" if legacy else None, "light": "true"})
    types = ask.offer("module", [{"id": t["key"], "name": f"{t['label']} ({t['count']})"} for t in data["types"]])
    entries = [e for e in data["entries"] if not module or e["_module"] == module]
    capped = {k: n for k, n in (data.get("capped") or {}).items() if not module or k == module}
    cap_rows = [(k, total, sum(1 for e in entries if e["_module"] == k)) for k, total in capped.items()]
    not_shown = sum(max(0, total - shown) for _, total, shown in cap_rows)
    deep = len(word) >= 2 and capped and not legacy   # a type has more than 500 waiting: the website asks the server, so an entry past the oldest 500 is found too
    listed = (await ask.reader.get(PENDING, {"module": module, "search": word, "light": "true"}))["entries"] if deep else entries
    # The site box: the person's own sites (a checker may have no site list, like the website), then any site of a waiting entry he can already see.
    try:
        mine = await ask.names("sites")
    except kit.HTTPException as error:
        if error.status_code != 403:
            raise
        mine = {}
    seen = {(e.get("_site_id") or e.get("site_id")): e["site_name"] for e in entries if (e.get("_site_id") or e.get("site_id")) and e.get("site_name")}
    sites = ask.offer("sites", [{"id": k, "name": v} for k, v in mine.items()] + sorted(({"id": k, "name": v} for k, v in seen.items() if k not in mine), key=lambda s: s["name"]))
    await ask.say("view")
    ask.words.append({"key": "module", "label": "Module", "value": module, "text": types.get(module, module) if module else "All Modules"})
    await ask.say("sites", "All Sites", own=sites)
    if legacy:
        ask.words.append({"key": "legacy", "label": "Purani: check nahi hui", "value": True, "text": "Haan"})
    if ask["late"]:
        ask.words.append({"key": "late", "label": "Sirf late", "value": True, "text": "Haan"})
    view = ask["view"]
    narrowed = [e for e in sorted(listed, key=lambda e: e.get("created_at") or "") if (not ask["sites"] or (e.get("_site_id") or e.get("site_id")) in ask["sites"])
                and (not word or found(e, word.lower())) and (not ask["date_from"] or dated(e) >= ask["date_from"]) and (not ask["date_to"] or dated(e) <= ask["date_to"])
                and (not ask["late"] or int(e.get("late_days") or 0) > 0)]   # the oldest waiting entry first; R-BUG-545: late only
    rows = [e for e in narrowed if e.get("checked_status") == ("flagged" if view == "flagged" else "unchecked")]
    shown, page = ask.rows([line(e) for e in rows])
    carry = {k: v for k, v in ask.carry().items() if k not in ("view", "module", "q")}
    pending, flagged = sum(1 for e in narrowed if e.get("checked_status") == "unchecked"), sum(1 for e in narrowed if e.get("checked_status") == "flagged")   # R-BUG-499
    table = b.table(f"{len(rows)} entries · sabse purani pehle", cols(("type", "Type"), ("status", "Status"), ("ref", "Ref no"), ("challan", "Company Challan No"), ("party", "Party"),
                                                                    ("site", "Site"), ("by", "By"), ("date", "Date", "date"), ("amount", "Amount", W), ("tds", "TDS"),
                                                                    ("note", "2nd Opinion reason / remarks")), shown)
    table["page"] = page
    kinds = [{"label": t["label"], "count": t["count"], "_open": open_link("checking", t["label"], **carry, module=t["key"])} for t in data["types"] if t["count"] or t["key"] == module]
    empty = ("No entries need 2nd opinion right now." if view == "flagged" else "No unchecked entries pending verification.")
    return b.section("checking", "Checking Dashboard", "Sirf dekhne ke liye: kitni entries check hona baaki hain. App se Verify / Reject / Flag nahi hota.", [
        b.headline("Unchecked", len(entries) + not_shown, "count", f"{len(entries)} on screen" if not_shown > 0 else ""),
        b.tiles([{**b.tile("All Pending", pending, "count", "rose"), "key": "all", "on": view != "flagged", "open": open_link("checking", "All Pending", **carry, module=module, view="all")},
                 {**b.tile("2nd Opinion", flagged, "count", "gold"), "key": "flagged", "on": view == "flagged", "open": open_link("checking", "2nd Opinion", **carry, module=module, view="flagged")},
                 *([{**b.tile("Purani: check nahi hui", data.get("legacy_total") or 0, "count", "slate"), "key": "legacy", "on": legacy,
                     "open": open_link("checking", "Purani: check nahi hui", legacy=None if legacy else "1")}] if (data.get("legacy_total") or 0) > 0 or legacy else [])]),
        b.table("Type-wise", cols(("label", "Module"), ("count", "Waiting", "count")), kinds) if kinds and not module else None,
        b.note("Search covers every waiting entry, not only the oldest 500.") if deep else None,
        b.note(" · ".join(f"{LABELS.get(k, k)}: {total} waiting, sabse purani {seen_} dikh rahi hain, {max(0, total - seen_)} aur baaki" for k, total, seen_ in cap_rows)
               + ". Inhe check karne par aage ki entries aayengi; search se koi bhi waiting entry mil jaayegi.") if cap_rows else None,
        table if rows else b.note(empty)])


REPORTS = [
    {"id": "checking", "group": "checking", "name": "Checking dashboard (sirf dekhna)", "website": "/checking", "rights": ["workflow.checking.view", "checking_view"], "read": checking,
     "source": [PENDING],
     "filters": [F("view", "All Pending / 2nd Opinion", "choice", choices=VIEWS, default="all"),
                 F("module", "Module", "one", "modules", "Khaali = All Modules. Jawab ke `applied.choices.module` me har type ke saath uski ginti bhi hai.", web="haan — har entry type, ginti ke saath"),
                 F("sites", "Sites", "multi", about="Khaali = All Sites. Chunne ke liye `applied.choices.sites`: aapki sites + waiting entries ki sites.",
                   web="aapki sites + jin sites ki entry waiting hai"),
                 F("q", "Search ref no, party...", "text", about="Ref no, challan / vehicle no, party, site, remarks, 2nd Opinion reason."), F("date_from", "From", "date"), F("date_to", "To", "date"),
                 F("legacy", "Purani: check nahi hui", "flag", about="Purani entries jo checking ka niyam aane se pehle ki hain."),
                 F("late", "Sirf late", "flag", about="Sirf wo entries jo apne din ke baad likhi gayi (har line par 'X din baad likhi'). All Pending / 2nd Opinion ginti bhi isi filter ki."),
                 F("offset", "Rows to skip", "number", hidden=True), F("limit", "Rows per page (50)", "number", default=50.0, hidden=True)],
     "levels": ["Company (ginti)", "Module", "Entry (list)"],
     "meaning": "Kitni entries check hona baaki hain: kul ginti, 'All Pending' (unchecked) aur '2nd Opinion' (flagged) alag, type-wise ginti, aur list — sabse purani pehle.",
     "intent": "Checking ka bojh dekhna: kya atka hai, kab se, kis site aur kis type ka.",
     "understand": "'All Pending' me sirf unchecked; pehla Reject ya Flag hui entries sirf '2nd Opinion' me (doosra checker faisla karta hai). Site / search / tareekh / late filter lagao to All Pending aur 2nd Opinion ki ginti bhi usi filter ki (website jaisi); Date = entry ka apna din. Ek type ki 500 se zyada entries waiting hon to sabse purani 500 hi aati hain aur upar line batati hai kitni aur baaki hain. "
                   "List 50-50 karke (website jaisa). App se koi entry kholi, pass ya flag nahi hoti — woh sirf website par.",
     "errors": "Kuch na ho to 'No unchecked entries pending verification.' / 'No entries need 2nd opinion right now.' Report check: Unchecked ki ginti, All Pending, 2nd Opinion aur type-wise ginti = website."},
]


async def check(run, reader):
    section, c = await run("checking", {}), kit.checked
    site = await reader.get(PENDING, {"light": "true"})
    entries, capped = site["entries"], site.get("capped") or {}
    more = sum(max(0, total - sum(1 for e in entries if e["_module"] == k)) for k, total in capped.items())
    tabs = {x["label"]: x["value"] for x in section["blocks"][1]["items"]}
    kinds = next((x for x in section["blocks"] if x["type"] == "table" and x["title"] == "Type-wise"), None)
    table = next((x for x in section["blocks"] if x["type"] == "table" and x["title"] != "Type-wise"), None)
    pending = sum(1 for e in entries if e.get("checked_status") == "unchecked")
    return [c("Unchecked: pipeline = website", section["blocks"][0]["value"], len(entries) + more), c("All Pending: pipeline = website", tabs["All Pending"], pending),
            c("2nd Opinion: pipeline = website", tabs["2nd Opinion"], sum(1 for e in entries if e.get("checked_status") == "flagged")),
            c("Type-wise: every type added = website", sum(r["count"] for r in kinds["rows"]) if kinds else 0, sum(t["count"] for t in site["types"])),
            c("List (All Pending): entries on the pipeline = website", table["page"]["total"] if table else 0, pending)]


CHECKS = {"checking": check}
