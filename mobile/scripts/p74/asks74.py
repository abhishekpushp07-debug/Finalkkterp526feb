"""Phase 74 (test-side only): the other asks (P-n), the page-hero asks and the 10-line summary for WEBSITE-FINAL.md."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p70"))

# was, report id(s), figures / target, priority, ask
_P = [
    ("P63-1", "`/create/bill`", "figures: ST7301 direct New Bill off; WA2606 `/create/bill/options/items` = 0 items", "low", "a test company where an Individual Bill can be saved (JRN-909 / JRN-910 untested)"),
    ("P63-2", "`/create`", "target: leave Individual Bill out of `types[]` when direct New Bill is off", "low", "or say so in its `about`; today the person fills the whole form first"),
    ("P63-3", "`/create/*/check`", "figures: Jaanch sends `warnings: []`, 01-PIPELINE §11 names `warning`", "low", "one name in guide and answer"),
    ("P63-4", "`/entries/{module}/{id}`", "figures: 0 history lines in the answer", "low", "a history line, so \"App se\" can be shown"),
    ("P63-5", "`/create/payment/options/slips`", "figures: 0 slips on ST7301 and WA2606", "low", "one unpaid slip on a test company"),
    ("P66-1", "`current-status`", "target: tile opens carry `sites` (today only `field`, `date_from`, `date_to`)", "medium", "under a Site filter the drill shows every site's entries"),
    ("P66-2", "`current-status.entries`", "target: confirm `{\"master\": {key, id}}` and `{\"checking\": {module, id}}` open shapes", "low", "or send yours"),
    ("P66-3", "`checking`", "target: rows send `entry` or `report`, not only a website `path`", "low", "a path-only open cannot open on the phone"),
    ("P67-1", "`bank-book`", "figures: 0 tables send `_group` / `_subtotal`", "low", "group / subtotal row markers"),
    ("P67-2", "`register.payments`", "figures: 89 reports with in / out columns and no `tone`", "low", "optional `tone` on a column"),
    ("P67-3", "`register.daily-kharch`", "figures: 265 empty-table answers with an empty `note`", "low", "an `empty` text per table"),
    ("P67-4", "`bank-book`", "figures: total row sends only `credit`, `debit`, `date`", "low", "confirm blank is right for untotalled columns"),
    ("P67-5", "`cash-day-book`, `checking`, `current-status.fdbg`", "figures: 20+ lines and no `page`", "medium", "`page.total` on every long table"),
    ("P68-1", "`company-insights`", "target: a website-made `bars` / `donut` / `columns` block when wanted", "low", "the app never makes a chart itself"),
    ("P68-2", "`full.operations.checking-status`", "figures: 12 pct tiles / columns, 90 text-% columns (\"Checked %\")", "low", "send them as kind `pct` with a number"),
    ("P68-3", "`full.operations.exception-report`", "figures: \"Biggest 5%\" is a count (13, 62, 146)", "low", "rename or confirm"),
    ("P68-4", "`quick.people.staff-advance`", "figures: about 3,600 `note` blocks before the first figure", "low", "an `about` field for report-level explanation"),
    ("P68-5", "`register.payments`", "target: where to draw row `_note` (app: last line of the facts sheet)", "low", "confirm or name a place"),
    ("P69-1", "`current-status`", "figures: 0 answers carry `as_of` / `generated_at`", "medium", "`as_of` on every answer (\"Abhi ka · <time>\")"),
    ("P69-2", "`company-insights`", "figures: 6+ long heading texts used as jump names", "low", "short headings or a `short` per heading"),
    ("P69-3", "`register.bills`", "target: optional `clearable: false` on a filter", "low", "for filters never to be cleared from a chip"),
    ("P69-4", "`register.bills`", "target: period shown once in the header (no period chip)", "low", "confirm"),
    ("P71-1", "`quick.suppliers.due-summary` (+5 position reports)", "figures: \"legacy retained invoice count\" sent as money2 → \"₹0.00\"", "medium", "kind `count`"),
    ("P71-2", "`full.parties.supplier-analysis` (+5)", "figures: 40–110-letter sentences sent as tiles", "low", "send them as a `facts` block"),
    ("P72-1", "`full.projects.site-performance`", "figures: margin −25,877.4 % on S1 Site; \"0%\" on 3 sites with revenue 0.00", "medium", "\"—\" when revenue is 0; flag margins beyond ±100 %"),
    ("P70-1", "every report (`current-status` first)", "target: `hero: true` on one column per table and one tile per page", "high", "the field behind section 2; the app keeps its own rule until then"),
]
P = [f"- P-{n} (was {w}) · report: {r} · {f} · priority: {p} — {a}" for n, (w, r, f, p, a) in enumerate(_P, 1)]

_FIXED = [
    ("current-status", "tiles", "the Net Status tile", "Recognised Income first"),
    ("lender-statements", "tiles", "Closing owed", "status fact and Loans count first"),
    ("cash-day-book", "tiles", "Closing (wallets)", "7th tile"),
    ("quick.suppliers.due-summary", "tiles", "payable now", "basis sentences and opening figures first"),
    ("quick.payments.due-vs-paid", "tiles", "payable now", "basis sentences first"),
    ("full.parties.supplier-analysis", "tiles", "net position", "opening figures first"),
    ("full.parties.subcontractor-analysis", "tiles", "net position", "opening figures first"),
    ("full.parties.labour-contractor-analysis", "tiles", "net position", "opening figures first"),
    ("quick.people.labour-subcontract", "tiles", "net position", "opening figures first"),
    ("quick.people.party-summary", "tiles", "verified gross payables", "\"missing history count\" (0)"),
    ("full.projects.site-performance", "tiles", "a company net profit tile", "only \"total sites\", \"best site\""),
    ("quick.sites.cost-split", "tiles", "total", "total is last"),
    ("quick.sites.due-snapshot", "tiles", "total due", "basis sentences first"),
    ("quick.people.staff-advance", "page", "its tiles before the 481-line table", "tiles after the table"),
    ("wallet-ledger", "tiles", "Closing balance", "5th tile"),
    ("staff-ledger", "tiles", "Closing balance", "5th tile"),
]


def page_heroes():
    """The hand-named page heroes, then every report whose first tile is a count (recorded answers)."""
    import snap70
    from cross70 import tiles

    out, seen = list(_FIXED), {r for r, *_ in _FIXED}
    for _g, _name, rid, *_ in snap70.screens():
        _k, body = snap70.answer(rid)
        ts = tiles(body) if isinstance(body, dict) and "blocks" in body else []
        money = next((t["label"] for t in ts if t.get("kind") in ("money", "money2")), None)
        if ts and ts[0].get("kind") == "count" and money and rid not in seen:
            out.append((rid, "tiles", f"\"{money}\"", f"\"{ts[0]['label']}\" (a count) first"))
            seen.add(rid)
    return out


def summary(c):
    return [
        "1. Namaste — yeh धर्म / SitePe owner phone app (guide 5.6.0) ki taraf se ek hi list hai, 19 Dec 2026 ki live recording par jaanchi gayi.",
        "2. App sirf website ke figures dikhata hai, khud koi hisaab nahi karta — isliye yeh sab sawaal website ke figures aur labels ke hain.",
        f"3. Section 1: {c['nc']} jagah do reports ek hi cheez ka alag figure dikhate hain (NC-n); {c['high']} \"high\" hain (party dues, salary, advance, loan, supplier due).",
        "4. Har NC me dono report ids, dono figures, farak, tareekh, aur website ki apni line (agar woh reason bataati hai) likhi hai.",
        f"5. Section 2: {c['h']} jagah \"hero\" figure (jo sabse pehle padha jaata hai) ka hint chahiye — ek column / ek tile par `hero: true`.",
        f"6. Section 3: {c['t']} cards par tap ka rasta (`open`) chahiye; har ek ke saath catalogue ki suggested report di hai.",
        f"7. Section 4: {c['p']} chhote asks (P-n): page.total, as_of time, kind count / pct, empty text, chart block wagairah.",
        f"8. \"Explained\" me {c['ex']} cheezein hain jo website ki apni note se sahi saabit hoti hain — inpar kuch nahi karna.",
        f"9. \"Done\" me {c['done']} cheezein: W-49…W-54, Category Kharch choices, As-on reports, ek din ka period text, pins ≤ 8, Privacy / Account delete links — dhanyavaad.",
        "10. Kripya har NC par batayein kaunsa figure sahi hai (ya label badlein); jawab ek baar me bhejein, hum phir live jaanch karenge.",
    ]
