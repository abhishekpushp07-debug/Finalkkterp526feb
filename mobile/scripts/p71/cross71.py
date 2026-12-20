"""Phase 71 cross checks (test-side only, read-only): the same figure in two reports — payment totals, bills, payables,
per bank and per party (payments; dues). Per-party lines are matched by the website's own party / bank name.
Sign note (test-side only): dues compared as "we owe = plus"; each source's own sign rule is quoted from its note.
"""
import json
import os

from cross70 import ASOF, FLOW, same
from sense70 import all_rows
import snap70
from snap70 import answer


def rec(k):
    v = snap70.MANIFEST.get(k)
    return (k, json.load(open(os.path.join(snap70.SNAP, v["file"])))["body"]) if v and v["status"] == 200 else (k, None)


TPD_SUP = "/reports/total-party-dues.type?type=supplier"
TXN_SUP = "/reports/quick.people.transactions?party_types=supplier"
PAY = ["register.payments", "full.financial.payments-analysis", "quick.payments.summary", "quick.payments.by-bank", "quick.payments.by-party-type", "full.parties.payment-history"]


def same_list():
    t = lambda label: ("tile", label)  # noqa: E731
    return [
        ("Net paid (all payments)", FLOW, [(r, t("Net paid")) for r in PAY] + [("full.operations.kpi-dashboard", t("Paid out")), ("register.payments", t("Total Amount"))]),
        ("Paid from bank", FLOW, [(r, t("Bank")) for r in PAY]),
        ("Bills · invoice value", FLOW, [("register.bills", t("Invoice value")), ("full.financial.bills-analysis", t("Invoice value")), ("register.bills", t("Total Amount")), ("full.parties.supplier-analysis", t("period invoice face")), ("quick.suppliers.due-summary", t("period invoice face"))]),
        ("Bills · outstanding", FLOW, [("register.bills", t("Outstanding")), ("full.financial.bills-analysis", t("Outstanding"))]),
        ("Challans · still to bill", ASOF, [("register.challans", t("To bill")), ("full.operations.mismatch-report", t("Still to bill")), ("full.operations.approval-workflow", t("Value to bill"))]),
        ("Gross payables (we owe)", ASOF, [("quick.people.party-summary", t("verified gross payables")), ("full.parties.credit-analysis", t("We owe")), ("quick.company.money-summary", t("You owe"))]),
        ("Gross receivables (they owe us)", ASOF, [("quick.people.party-summary", t("verified gross receivables")), ("full.parties.credit-analysis", t("They owe us")), ("quick.company.money-summary", t("Owed to you"))]),
        ("Supplier dues", ASOF, [("total-party-dues", ("row", "Party types", "type", "Supplier", "dues")), (rec(TPD_SUP), t("Dues · 71 parties")), (rec(TXN_SUP), t("closing balance"))]),
        ("Retention held", ASOF, [("register.bills", t("Retention held")), ("subcontract.report", t("Retention roka")), ("full.parties.credit-analysis", ("total", "Per party", "retention_held")), ("quick.suppliers.transactions", t("closing held retention"))]),
        ("Individual TDS held", ASOF, [("register.bills", t("Individual TDS")), ("full.parties.credit-analysis", ("total", "Per party", "tds_held")), ("quick.suppliers.transactions", t("closing tax due"))]),
    ]


def table_map(src, title, keycol, valcol, sign=1):
    """name → sum of the website's figure over every recorded line (lines of one name added, e.g. one party on 3 sites)."""
    key, body = answer(src) if not src.startswith("/") else rec(src)
    tb = next((b for b in (body or {}).get("blocks", []) if b.get("type") == "table" and b["title"].startswith(title)), None)
    if not tb:
        return {}, False
    rows, want, have = all_rows(key, tb)
    out = {}
    for r in rows if rows is not None else tb["rows"]:
        if isinstance(r.get(valcol), (int, float)) and r.get(keycol):
            out[r[keycol]] = round(out.get(r[keycol], 0) + sign * r[valcol], 2)
    return out, rows is not None


def ledgers():
    """Recorded party ledgers: the Closing Balance with the headline's side (Amount Due = we owe, Advance Paid = they owe us)."""
    out = {}
    for k in snap70.MANIFEST:
        if k.startswith("/reports/ledger?party=") and "&" not in k:
            _, b = rec(k)
            tiles = {t["label"]: t["value"] for bl in b["blocks"] if bl["type"] == "tiles" for t in bl["items"]}
            head = next((x["label"] for x in b["blocks"] if x["type"] == "headline"), "")
            if "Closing Balance" in tiles:
                out[b["applied"]["filters"][0]["text"]] = tiles["Closing Balance"] * (-1 if head.startswith("Advance") else 1)
    return out, True


def pair(note, thing, a, b):
    (na, da, ca), (nb, db, cb) = a, b
    common = sorted(set(da) & set(db))
    if not common:
        return
    bad = [(n, da[n], db[n]) for n in common if abs(da[n] - db[n]) > 0.011]
    part = "" if ca and cb else " (one side has only its recorded lines)"
    res = "pass" if not bad else ("fail" if ca and cb else "info")
    figs = f"{len(common)} matched{part}" + ("; " + "; ".join(f"{n}: {x:,.2f} vs {y:,.2f}" for n, x, y in bad[:4]) if bad else "")
    note(f"{na} ↔ {nb}", thing, "same figure per name", res, f"{len(bad)} of {figs}" if bad else figs, [round(y - x, 2) for _, x, y in bad[:4]] or None)


def per_name(note):
    banks = [("register.payments", *table_map("register.payments", "Bank-wise", "bank_account", "amount")),
             ("quick.payments.by-bank", *table_map("quick.payments.by-bank", "By Bank", "bank_account", "amount")),
             ("full.parties.payment-history", *table_map("full.parties.payment-history", "By Bank", "bank_account", "amount"))]
    parties = [(r, *table_map(r, "By Party", "party", "amount")) for r in ("full.financial.payments-analysis", "quick.payments.by-party-type", "full.parties.payment-history")]
    net = [("total-party-dues.type (supplier)", *table_map(TPD_SUP, "Supplier", "party", "status", -1)),
           ("quick.people.transactions (supplier)", *table_map(TXN_SUP, "Parties", "party", "closing_balance")),
           ("ledger", *ledgers()), ("full.parties.credit-analysis (−net)", *table_map("full.parties.credit-analysis", "Per party", "party", "net", -1))]
    gross = [("quick.people.party-summary", *table_map("quick.people.party-summary", "Payables", "party", "amount")),
             ("quick.company.money-summary", *table_map("quick.company.money-summary", "You owe", "name", "amount")),
             ("full.parties.credit-analysis (we owe)", *table_map("full.parties.credit-analysis", "Per party", "party", "we_owe"))]
    for thing, srcs in (("Net paid per bank", banks), ("Net paid per party", parties), ("Party due, net of advance", net), ("Party payable, gross", gross)):
        for i in range(len(srcs)):
            for j in range(i + 1, len(srcs)):
                pair(note, thing, srcs[i], srcs[j])


def run(note):
    for thing, how, places in same_list():
        same(thing, how, places, note)
    per_name(note)
