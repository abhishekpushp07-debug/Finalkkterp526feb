"""P2 reports (/reports/p2): the website's five reports. The website's screen draws whatever tiles and columns the answer carries; the same rules are used here."""
import re

from . import kit
from .kit import F, b

M = "money2"
BASE = "/api/p2-reports"
MODES = {"upi": "UPI", "bank": "Bank", "cash": "Cash", "neft": "NEFT", "rtgs": "RTGS", "imps": "IMPS", "cheque": "Cheque"}
CAPS = re.compile(r"\b(ytd|upi|gst|tds|fy)\b", re.IGNORECASE)
REPORTS_ = [("p2.deal-summary", "P2 Deal Summary", "/deal-summary", "Origin cohort and cutoff collections",
             "Har P2 deal: bill, commission, net receivable, kitna mila, kitna baaki.", "P2 ke saare deals ek nazar me."),
            ("p2.pending", "P2 Pending (Outstanding)", "/pending", "Cutoff receivables and period bridge",
             "Jin deals ka paisa aana baaki hai: baaki rakam, kitne din purana; aur period ka bridge (opening → closing).", "Kis se kitna lena baaki hai, sabse purana kaun."),
            ("p2.receipts", "P2 Receipts Register", "/receipts", "Actual channel, account, custody and reference",
             "P2 me aaya har paisa: tareekh, receipt no., party, deal, rakam, mode, bank / cash custody, reference.", "P2 ka paisa kab, kaise, kahan aaya."),
            ("p2.commission-cost", "P2 Commission Cost", "/commission-cost", "Dated commission originals and contras",
             "Commission ka kharcha: period me, is financial year me, aur har deal ki commission entry.", "P2 par commission kitna laga."),
            ("p2.party-statement", "P2 Party Statement", "/party-statement", "Opening and chronological source movements",
             "Ek party ka P2 statement: opening aur tareekh-wise har movement.", "Ek P2 party ka poora hisaab.")]


def label(key):
    text = CAPS.sub(lambda m: m.group(0).upper(), key.replace("_", " "))
    text = re.sub(r"\bpct\b", "%", text, flags=re.IGNORECASE)
    return " ".join(w[:1].upper() + w[1:] for w in text.split(" "))


def kind_of(key, values):
    """The website formats by the key's name: a date, a count, a percent, otherwise rupees to the paisa."""
    if re.search(r"(^|_)date$", key) or key == "date":
        return "date"
    if not any(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values):
        return "text"
    if re.search(r"count|deals|days", key):
        return "count"
    if re.search(r"pct|rate", key):
        return "pct_text"
    return M


def cell(key, kind, value):
    if value is None:
        return None if kind != "text" or re.search(r"mode|last4|reference|account", key) else "Unavailable"
    if kind == "pct_text":
        return f"{value}%"
    if re.search(r"(^|_)mode$", key) and isinstance(value, str):
        return MODES.get(value.lower(), value)
    return value


def tiles(values, title=""):
    items = []
    for key, value in (values or {}).items():
        kind = kind_of(key, [value])
        items.append(b.tile(label(key), cell(key, kind, value), "text" if kind == "pct_text" else kind))
    return b.tiles(items, title) if items else None


def reader_for(report_id, name, endpoint, about):
    async def read(ask):
        data = await ask.reader.get(BASE + endpoint, {"date_from": ask["date_from"], "date_to": ask["date_to"], "party_ids": ask["party"], "party_id": ask["party"]})
        name = next((r["party"] for r in data.get("data") or [] if r.get("party")), None)   # the party's name as the report itself writes it
        if ask["party"] and name:
            ask.words.append({"key": "party", "label": "Supplier / Party", "value": ask["party"], "text": name})
        elif ask["party"]:
            await ask.say("party")
        period = data.get("period") or {}
        ask.period = {"kind": "range" if period.get("from") else "as_of", "from": period.get("from"), "to": period.get("to"),
                      "text": f"{period.get('from') or 'All prior origins'} → {period.get('to')}"}
        rows = data.get("data") or []
        keys = [k for k in dict.fromkeys(k for row in rows for k in row) if not k.startswith("_") and not re.search(r"(^|_)id$", k)]
        kinds = {k: kind_of(k, [row.get(k) for row in rows]) for k in keys}
        lines = [{k: cell(k, kinds[k], row.get(k, "")) for k in keys} for row in rows]
        shown, page = ask.page(lines)
        table = b.table(f"{len(rows)} records · totals cover the full filtered result",
                        [b.col(k, label(k), "text" if kinds[k] == "pct_text" else kinds[k]) for k in keys], shown,
                        note="Khaali rakam (—) = website par 'Unavailable': us line ka source poora nahi mila.")
        table["page"] = page
        unresolved = (data.get("incomplete_position_count") or 0) + (data.get("unresolved_posting_count") or 0) + (data.get("unresolved_custody_count") or 0)
        return b.section(report_id, name, about, [
            b.note(data.get("basis") or ""), b.note(data["evidence_status"]) if data.get("evidence_status") else None,
            b.note(f"Incomplete source coverage: {unresolved} unresolved record(s). Displayed totals are known subtotals.") if unresolved else None,
            tiles(data.get("tiles")), tiles(data.get("period_bridge"), "Period bridge"), table if rows else b.note("No matching activity or positions.")])
    return read


PARTY = F("party", "Supplier / Party", "one", "parties", "Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango.",
          web="nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)")
FILTERS = [PARTY, F("date_from", "From", "date", about="Khaali = shuru se."), F("date_to", "To", "date", about="Khaali = aaj."), *[f for f in kit.PAGING if f["key"] != "q"]]
REPORTS = [{"id": rid, "group": "p2", "name": name, "website": f"/reports/p2 → {name}", "rights": ["reports.p2_reports.view"], "read": reader_for(rid, name, endpoint, about),
            "source": [BASE + endpoint], "filters": FILTERS, "levels": ["Company", "Deal / receipt (100 per page)"], "meaning": meaning, "intent": intent,
            "understand": "Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. "
                          "Party chunne par sirf us party ke deals.",
            "errors": "Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile."}
           for rid, name, endpoint, about, meaning, intent in REPORTS_]
SUMS = {"p2.deal-summary": [("total_bill", "bill_amount"), ("received", "received"), ("pending", "pending")], "p2.pending": [("total_pending", "pending")],
        "p2.receipts": [("total_received", "amount")]}


def checker(report_id, endpoint):
    async def check(run, reader):
        section = await run(report_id, {})
        site, c = await reader.get(BASE + endpoint), kit.checked
        shown = {t["label"]: t["value"] for x in section["blocks"] if x["type"] == "tiles" and not x["title"] for t in x["items"]}
        number = lambda v: float(v.rstrip("%")) if isinstance(v, str) else v
        out = [c(f"{label(key)}: pipeline = website", number(shown.get(label(key))), value) for key, value in (site.get("tiles") or {}).items() if isinstance(value, (int, float))]
        for tile, field in SUMS.get(report_id, []):
            if all(isinstance(r.get(field), (int, float)) for r in site["data"]):
                out.append(c(f"{label(tile)}: every line added = tile", round(sum(r[field] for r in site["data"]), 2), site["tiles"][tile]))
        table = next((x for x in section["blocks"] if x["type"] == "table"), None)
        out.append(c("Records: pipeline = website", table["page"]["total"] if table else 0, len(site["data"])))
        return out
    return check


CHECKS = {rid: checker(rid, endpoint) for rid, _, endpoint, *_ in REPORTS_}
