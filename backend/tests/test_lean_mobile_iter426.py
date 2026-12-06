"""Lean guard (2026-12-06): key screens on a small Android (360) and an iPhone (390) as the Owner - nothing wider than the
phone, no cut totals, no tap smaller than 32 px, no label pushed out of its button, no page error, no failed call, nothing written by opening a page.
Needs Chromium for Playwright (python3 -m playwright install chromium); the full sweep is `mobile_audit.py ST7301 <label>`."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "lean"))

ROUTES = ["dashboard", "bills", "payments", "challans", "checking", "fd", "bg", "loans", "p2", "other-income", "budget",
          "reports/old", "settings/sites", "owner-alerts", "inventory/ledger", "roznamcha/expenses", "salary/payments", "bills/new",
          "salary/payroll", "other-expenses"]


def test_key_screens_fit_phones():
    import mobile_audit
    mobile_audit.main(["ST7301", "guard", *ROUTES])
    rows = json.load(open("/root/sal/mobile/guard.json"))
    assert len(rows) == 2 * len(ROUTES)
    bad = [(r["phone"], r["route"], {k: r.get(k) for k in ("wide", "cut", "small", "squeezed", "errors", "api_5xx", "writes", "fail", "signed_out") if r.get(k)})
           for r in rows if r.get("wide") or r.get("cut") or r.get("smallCount") or r.get("squeezed") or r.get("errors") or r.get("api_5xx") or r.get("writes")
           or r.get("fail") or r.get("signed_out")]
    assert not bad, bad


def test_ceo_console_fits_phones():
    import mobile_audit
    mobile_audit.main(["CEO", "guard_ceo", "ceo", "ceo/broadcasts", "ceo/company/:companyId"])
    rows = json.load(open("/root/sal/mobile/guard_ceo.json"))
    assert len(rows) == 6
    bad = [(r["phone"], r["route"]) for r in rows if r.get("wide") or r.get("cut") or r.get("smallCount") or r.get("squeezed")
           or r.get("errors") or r.get("api_5xx") or r.get("writes") or r.get("fail") or r.get("signed_out")]
    assert not bad, bad
