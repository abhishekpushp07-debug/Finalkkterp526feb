"""Lean audit Phase 2, money + Checking (2026-12-06), read-only guards.
- Every party ledger adds up, and Dues Book / Site parties / Total party dues / Party aggregate = - ledger closing.
- Every counting bill / payment sits in its party ledger once, with its own amount (payments: cash + TDS rows together).
- Site trace: every line = its entries, every bridge adds up. The Total Expense / Status bridges once used the old card formula and
  showed false 'not matching' (ST7301 S1 Site 191,374.81 = Advance to Supplier + Site transfer kharcha); now the cards' own rule.
- No Checked / 2nd Opinion / Rejected entry kept its decision after a content Edit.
- Current Status drill-downs never count a final Rejected entry (reference lists may show it at 0, named REJECTED)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools", "lean"))
sys.path.insert(0, "/app/backend")

CODES = ["ST7301", "FU1750", "WA2606", "PR1212"]


def test_ledgers_add_up_and_match_dues_reports():
    import money_ledgers
    assert money_ledgers.main(CODES) == 0


def test_bills_and_payments_sit_in_their_ledgers_with_their_amounts():
    import money_sources
    assert money_sources.main(CODES) == 0


def test_site_traces_match_lines_and_bridges():
    import money_traces
    assert money_traces.main(CODES) == 0


def test_site_trace_total_expense_bridge_uses_the_cards_rule():
    from money_ledgers import API, MongoClient, owner_session
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    s = owner_session(db, db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1, "code": 1}))
    d = s.get(API + "/simple-reports/company/site-trace", timeout=180).json()
    expense = next(b for b in d["bridges"] if b["label"].startswith("Total Expense"))
    import kharcha_live
    adv = ["Advance to Supplier"] if kharcha_live.advance_in_total() else []   # Pocket 1 (owner 2026-12-07): supplier advance is information only
    assert [p["label"] for p in expense["parts"]] == ["Bill Value", *adv, "Total expense excl suppl", "Site transfer kharcha"]
    assert d["all_match"] is True


def test_no_decision_survives_a_content_edit():
    import checking_edits
    assert checking_edits.main() == 0


def test_drilldowns_never_count_a_rejected_entry():
    import checking_drills
    assert checking_drills.main(CODES) == 0
