"""Phase 2.1c (owner 2026-12-07 §4): 'Jama (wapas lena hai)' on the card, its drilldown and the Insights card — one number, sirf jaankari.
Writes small TEST entries in ST7301 only."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_p21_payment_purpose import BASE_URL, ids, pay, s
from test_p21b_deposit_refund import refund

PERIOD = {"from_date": "2026-04-01", "to_date": "2026-12-31"}


def card():
    t = s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params=PERIOD, timeout=250).json()
    return t["company_totals"], {r["site_id"]: r for r in t["site_table"]}


def drill(site=None):
    params = {"field": "jama_outstanding", "date_from": PERIOD["from_date"], "date_to": PERIOD["to_date"], **({"site_id": site} if site else {})}
    return s().get(f"{BASE_URL}/api/simple-reports/company/partb-drilldown", params=params, timeout=250).json()


def insights_card():
    k = s().get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
                params={"date_from": PERIOD["from_date"], "date_to": PERIOD["to_date"]}, timeout=280).json()["kpis"]
    return next(x for x in k if x["label"] == "Jama (wapas lena hai)")


def test_jama_line_moves_with_jama_and_wapsi_and_stays_out_of_the_total():
    sub, _, site, bank = ids()
    before, sites_before = card()
    jama = pay(sub, "subcontractor", site, bank, amount=9, payment_purpose="deposit", deposit_kind="other").json()["payment"]
    mid, _ = card()
    assert abs(mid["jama_outstanding"] - before["jama_outstanding"] - 9) < 0.01
    assert abs(mid["total_expense"] - before["total_expense"] - 9) < 0.01          # kharcha once, on the day given — not again via the line
    assert refund(jama["id"], bank, 4).status_code == 200
    after, sites_after = card()
    assert abs(after["jama_outstanding"] - mid["jama_outstanding"] + 4) < 0.01
    assert abs(after["total_expense"] - mid["total_expense"] + 4) < 0.01           # wapsi: minus kharcha
    assert abs(sites_after[site]["jama_outstanding"] - sites_before[site]["jama_outstanding"] - 5) < 0.01


def test_card_drill_and_insights_say_the_same():
    totals, sites = card()
    d = drill()
    assert d["meta"]["info_only"] and abs(d["total"] - totals["jama_outstanding"]) < 0.01
    assert abs(sum(r["amount"] for r in d["rows"]) - d["total"]) < 0.01
    row = d["rows"][0]
    assert {"party", "party_type", "kind", "date", "given", "returned", "amount"} <= set(row)
    assert abs(row["given"] - row["returned"] - row["amount"]) < 0.01
    side = {x["label"]: x["amount"] for x in d["meta"]["side_lines"]}
    assert abs(side["Retention (govt ke paas ruka)"] - totals["retention_outstanding"]) < 0.01
    assert "FD mein pada mool" in side
    k = insights_card()
    assert abs(k["value"] - totals["jama_outstanding"]) < 0.01
    by_type = next(sec for sec in k["details"]["extra_sections"] if sec["title"] == "Type-wise")["rows"]
    assert abs(sum(r["value"] for r in by_type if not r["label"].startswith("=")) - k["value"]) < 0.01
    one = next(sid for sid, r in sites.items() if r.get("jama_outstanding"))
    assert abs(drill(one)["total"] - sites[one]["jama_outstanding"]) < 0.01
    assert all(r["site_id"] == one for r in drill(one)["rows"])
