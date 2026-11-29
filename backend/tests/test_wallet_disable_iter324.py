"""Pockets W1 + W2 (2026-11-29): a wallet that still holds cash can be disabled by the Owner / Super Admin; its cash then
leaves every wallet total and shows on its own "Disabled wallets (not in total)" line. Entries, ledgers and flows never change.
Real HTTP, WA2606 only. One fixture wallet "TEST W1 Disabled Cash" (opening 4,200) is reused and left DISABLED at the end,
so the company's totals end exactly where they started."""
import datetime

import pytest

from auth_session_helper import BASE_URL, login_session

NAME = "TEST W1 Disabled Cash"
TODAY = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).date().isoformat()
PAIRS = [("wallet_total", "wallet_apart"), ("wallet_known", "wallet_apart"), ("book_closing", "book_apart_closing"), ("book_opening", "book_apart_opening"),
         ("flow_closing", "flow_apart_closing"), ("flow_opening", "flow_apart_opening"), ("stmt_closing", "stmt_apart_closing"),
         ("stmt_opening", "stmt_apart_opening"), ("money_cash", "money_apart"), ("money_liquid", "money_apart"), ("fin_closing", "fin_apart")]
FLOWS = ["book_cash_in", "book_cash_out", "flow_money_in", "flow_money_out", "flow_transfers_in", "flow_transfers_out", "flow_introduced",
         "stmt_net_operating", "stmt_net_other", "stmt_money_in", "stmt_money_out", "fin_money_in", "fin_money_out", "wallet_count", "flow_accounts"]


def get(session, path, **params):
    r = session.get(f"{BASE_URL}/api{path}", params=params, timeout=120)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


def toggle(session, wallet_id, **params):
    return session.put(f"{BASE_URL}/api/roznamcha/wallets/{wallet_id}/toggle", params=params, timeout=60)


def numbers(session):
    """Every wallet total the app shows, and the disabled-wallet line beside it."""
    wallet = get(session, "/roznamcha-reports/wallet-balances")["sections"]
    book = get(session, "/reports/cash-day-book", date_from="0001-01-01")
    flow = get(session, "/simple-reports/company/cashflow")["sections"]
    stmt = get(session, "/reports/financial/cash-flow", from_date="2026-04-01")["sections"]
    money = get(session, "/simple-reports/company/money-summary")["sections"]
    fin = get(session, "/reports/financial/summary", from_date="2026-04-01")["sections"]
    w, b, f, s, m, n = wallet["summary"], book["summary"], flow["summary"], stmt["summary"], money["summary"], fin["summary"]
    values = {"wallet_total": w["total_balance"], "wallet_known": w["known_recorded_balance"], "wallet_apart": w.get("disabled_wallets_not_in_total", 0),
              "wallet_count": w["total_wallets"], "book_closing": b["closing"], "book_opening": b["opening"], "book_apart_closing": b.get("disabled_closing", 0),
              "book_apart_opening": b.get("disabled_opening", 0), "book_cash_in": b["cash_in"], "book_cash_out": b["cash_out"],
              "flow_closing": f["closing"], "flow_opening": f["opening"], "flow_apart_closing": f.get("disabled_wallets_closing", 0),
              "flow_apart_opening": f.get("disabled_wallets_opening", 0), "flow_money_in": f["money_in"], "flow_money_out": f["money_out"],
              "flow_transfers_in": f["transfers_in"], "flow_transfers_out": f["transfers_out"], "flow_introduced": f["opening_introduced"],
              "flow_accounts": f["account_count"], "stmt_closing": s["closing_liquid"], "stmt_opening": s["opening_liquid"],
              "stmt_apart_closing": s.get("disabled_wallets_closing", 0), "stmt_apart_opening": s.get("disabled_wallets_opening", 0),
              "stmt_net_operating": s["net_operating"], "stmt_net_other": s["net_other"], "stmt_money_in": s["money_in"], "stmt_money_out": s["money_out"],
              "money_cash": m["cash_balance"], "money_liquid": m["liquid_money"], "money_apart": m.get("disabled_wallet_cash", 0),
              "fin_closing": n["closing_liquid"], "fin_apart": n.get("disabled_wallet_cash", 0), "fin_money_in": n["money_in"], "fin_money_out": n["money_out"]}
    return {"values": values, "wallet": wallet, "book": book, "flow": flow, "stmt": stmt, "money": money}


@pytest.fixture(scope="module")
def owner():
    return login_session("WA2606", "9111102606")


@pytest.fixture(scope="module")
def wallet(owner):
    """The one fixture wallet, enabled and holding cash when the journey starts; disabled again when it ends."""
    rows = get(owner, "/roznamcha/wallets", include_inactive="true")["wallets"]
    found = next((w for w in rows if w["name"] == NAME), None)
    if not found:
        r = owner.post(f"{BASE_URL}/api/roznamcha/wallets", json={"wallet_type": "OFFICE", "owner_id": "office", "name": NAME,
                                                                 "opening_balance": 4200, "opening_date": "2026-06-01"}, timeout=60)
        assert r.status_code == 200, r.text
        found = r.json()["wallet"]
    elif not found["active"]:
        assert toggle(owner, found["id"]).status_code == 200
    yield found
    now = next(w for w in get(owner, "/roznamcha/wallets", include_inactive="true")["wallets"] if w["id"] == found["id"])
    if now["active"]:
        toggle(owner, found["id"], with_balance="true")


@pytest.fixture(scope="module")
def story(owner, wallet):
    """before = wallet enabled; after = the same wallet disabled with its cash still inside."""
    before = numbers(owner)
    ledger_before = get(owner, f"/roznamcha/ledger/{wallet['id']}", limit=50)
    asked = toggle(owner, wallet["id"])
    done = toggle(owner, wallet["id"], with_balance="true")
    after = numbers(owner)
    return {"before": before, "after": after, "asked": asked, "done": done, "ledger_before": ledger_before,
            "cash": ledger_before["summary"]["current_balance"]}


def test_owner_is_shown_the_balance_before_a_funded_wallet_is_disabled(story):
    assert story["cash"] > 0
    assert story["asked"].status_code == 409
    text = story["asked"].json()["detail"]
    assert text.startswith("This wallet holds") and f"{story['cash']:,.2f}" in text and "remaining cash" in text and "not count in total cash" in text
    assert story["done"].status_code == 200 and story["done"].json()["active"] is False


def test_old_total_equals_new_total_plus_the_disabled_line_on_every_screen(story):
    old, new = story["before"]["values"], story["after"]["values"]
    for total, apart in PAIRS:
        moved = round(new[apart] - old[apart], 2)
        assert round(old[total], 2) == round(new[total] + moved, 2), f"{total}: {old[total]} != {new[total]} + {moved}"
    for key in ("wallet_total", "book_closing", "flow_closing", "stmt_closing", "money_cash", "money_liquid", "fin_closing"):
        assert round(old[key] - new[key], 2) == story["cash"], key
    for key in ("wallet_apart", "book_apart_closing", "flow_apart_closing", "stmt_apart_closing", "money_apart", "fin_apart"):
        assert round(new[key] - old[key], 2) == story["cash"], key


def test_flows_counts_and_entries_do_not_change(story):
    old, new = story["before"]["values"], story["after"]["values"]
    for key in FLOWS:
        assert old[key] == new[key], f"{key}: {old[key]} -> {new[key]}"
    for name in ("money_in", "money_out", "lines", "transfers"):
        assert story["before"]["flow"][name] == story["after"]["flow"][name], name
    assert story["before"]["stmt"]["statement"] == story["after"]["stmt"]["statement"]
    assert story["before"]["book"]["segments"] == story["after"]["book"]["segments"]


def test_disabled_wallet_keeps_its_own_line_and_every_proof_still_ties(story, wallet):
    after = story["after"]
    row = next(r for r in after["wallet"]["breakdown"] if r["source_id"] == wallet["id"])
    assert row["active"] is False and row["current_balance"] == story["cash"]
    assert after["wallet"]["breakdown"][-1]["active"] is False   # disabled wallets are listed last
    proofs = {p["entity_id"]: p for p in after["wallet"]["reconciliation"]}
    assert proofs["selected-wallets"]["status"] == "matched" and proofs["selected-wallets"]["closing"] == after["values"]["wallet_total"]
    assert proofs["disabled-wallets"]["status"] == "matched" and proofs["disabled-wallets"]["closing"] == after["values"]["wallet_apart"]
    assert proofs[wallet["id"]]["status"] == "matched"
    assert wallet["id"] not in [a["account_id"] for a in after["flow"]["by_account"]]
    apart = next(a for a in after["flow"]["disabled_wallets"] if a["account_id"] == wallet["id"])
    assert apart["closing"] == story["cash"] and apart["difference"] == 0 and apart["disabled"] is True
    assert all(a["difference"] in (0, None) for a in after["flow"]["by_account"])
    assert wallet["id"] not in [a["account_id"] for a in after["stmt"]["by_account"]] + [a["account_id"] for a in after["money"]["accounts"]]
    assert wallet["id"] in [a["account_id"] for a in after["stmt"]["disabled_wallets"]] and wallet["id"] in [a["account_id"] for a in after["money"]["disabled_wallets"]]
    block = next(b for b in after["money"]["blocks"] if b["key"] == "disabled_wallet_cash")
    assert block["label"] == "Disabled wallets (not in total)" and block["amount"] == after["values"]["money_apart"]
    line = next(w for w in after["book"]["wallets"] if w["wallet_id"] == wallet["id"])
    assert line["disabled"] is True and line["closing"] == story["cash"] and after["book"]["wallets"][-1].get("disabled") is True
    # the cash statement still ties once the disabled line is put back beside opening and closing
    f = after["values"]
    assert round(f["flow_opening"] + f["flow_apart_opening"] + f["flow_introduced"] + f["flow_money_in"] - f["flow_money_out"]
                 + f["flow_transfers_in"] - f["flow_transfers_out"], 2) == round(f["flow_closing"] + f["flow_apart_closing"], 2)


def test_disabled_wallet_is_in_no_picker_and_raises_no_low_alert(owner, story, wallet):
    assert wallet["id"] not in [w["id"] for w in get(owner, "/roznamcha/wallets")["wallets"]]
    listed = next(w for w in get(owner, "/roznamcha/wallets", include_inactive="true")["wallets"] if w["id"] == wallet["id"])
    assert listed["active"] is False and listed["is_low"] is False and listed["current_balance"] == story["cash"]
    assert wallet["id"] not in [w["id"] for w in get(owner, "/daily-kharch/options")["wallets"]]
    assert wallet["id"] not in [w["id"] for w in get(owner, "/roznamcha/low-limit")["low_wallets"]]


def test_no_new_entry_from_or_into_a_disabled_wallet(owner, story, wallet):
    factory = get(owner, "/roznamcha/factory-cash")["wallet"]["id"]
    site = get(owner, "/sites")
    site_id = (site.get("sites") or site.get("data") or site)[0]["id"]
    moves = [("transfer", {"from_wallet_id": wallet["id"], "to_wallet_id": factory, "amount": 10, "entry_date": TODAY}),
             ("transfer", {"from_wallet_id": factory, "to_wallet_id": wallet["id"], "amount": 10, "entry_date": TODAY}),
             ("adjustment", {"wallet_id": wallet["id"], "amount": 1, "entry_date": TODAY, "entry_type": "CREDIT", "reason": "TEST W1 blocked"}),
             ("expense", {"wallet_id": wallet["id"], "amount": 5, "entry_date": TODAY, "site_id": site_id, "paid_to_name": "TEST W1",
                          "category": "Daily Expense", "payment_mode": "cash"})]
    for path, body in moves:
        r = owner.post(f"{BASE_URL}/api/roznamcha/{path}", json=body, timeout=60)
        assert r.status_code == 409, f"{path}: {r.status_code} {r.text[:200]}"
    ledger = get(owner, f"/roznamcha/ledger/{wallet['id']}", limit=50)
    assert ledger["wallet"]["active"] is False
    assert ledger["total"] == story["ledger_before"]["total"] and ledger["summary"] == story["ledger_before"]["summary"]
    assert ledger["entries"] == story["ledger_before"]["entries"]


def test_factory_cash_wallet_can_never_be_disabled(owner, story):
    factory = get(owner, "/roznamcha/factory-cash")["wallet"]
    for params in ({}, {"with_balance": "true"}):
        r = toggle(owner, factory["id"], **params)
        assert r.status_code == 409 and "Factory Cash Wallet cannot be disabled" in r.json()["detail"]
    assert get(owner, "/roznamcha/factory-cash")["wallet"]["active"] is True


def test_a_person_without_the_wallet_edit_right_cannot_disable_or_enable(story, wallet):
    checker = login_session("WA2606", "9111102607")
    for params in ({}, {"with_balance": "true"}):
        assert toggle(checker, wallet["id"], **params).status_code == 403


def test_enable_brings_the_cash_back_into_every_total_and_entries_work_again(owner, story, wallet):
    r = toggle(owner, wallet["id"])
    assert r.status_code == 200 and r.json()["active"] is True
    assert numbers(owner)["values"] == story["before"]["values"]
    assert wallet["id"] in [w["id"] for w in get(owner, "/roznamcha/wallets")["wallets"]]
    for kind in ("CREDIT", "DEBIT"):   # +1 then -1 inside this TEST wallet only: its balance ends where it began
        r = owner.post(f"{BASE_URL}/api/roznamcha/adjustment", json={"wallet_id": wallet["id"], "amount": 1, "entry_date": TODAY, "entry_type": kind,
                                                                    "reason": "TEST W1 enabled again"}, timeout=60)
        assert r.status_code == 200, r.text
    assert get(owner, f"/roznamcha/ledger/{wallet['id']}", limit=50)["summary"]["current_balance"] == story["cash"]
    again = toggle(owner, wallet["id"], with_balance="true")
    assert again.status_code == 200 and again.json()["active"] is False
    final = numbers(owner)["values"]   # the +1 / -1 are real flows; every total and every disabled line is back where it was
    for key in sorted({k for pair in PAIRS for k in pair}):
        assert final[key] == story["after"]["values"][key], key


def test_disable_and_enable_are_in_the_wallet_history(owner, story, wallet):
    events = get(owner, "/global-audit", record_id=wallet["id"], limit=20)["events"]
    flips = [(e["changed_fields"]["active"]["new"], e.get("user_name")) for e in events if "active" in (e.get("changed_fields") or {})]
    assert flips[:3] == [(False, "WK Owner"), (True, "WK Owner"), (False, "WK Owner")], flips   # newest first: disabled, enabled, disabled


# ── the rule itself, for a person who has the wallet edit right but is not Owner / Super Admin (no such test user exists) ──
async def _toggle_as(monkeypatch, user, wallet, balance, with_balance=False):
    import sys
    sys.path.insert(0, "/app/backend")
    from routers import roznamcha
    saved = {}

    async def source(_user, _wallet_id, active=True):
        return wallet

    async def held(_wallet, _cid):
        return balance

    async def audit(*args, **kwargs):
        saved["audit"] = args[3]

    class Wallets:
        async def update_one(self, _query, change):
            saved["active"] = change["$set"]["active"]

    class Db:
        roznamcha_wallets = Wallets()

    for name, fake in (("get_wallet_source", source), ("balance_of", held), ("create_audit_log", audit), ("db", Db())):
        monkeypatch.setattr(roznamcha, name, fake)
    try:
        return (await roznamcha.toggle_wallet("w1", with_balance, user))["active"], saved
    except roznamcha.HTTPException as exc:
        return exc, saved


STAFF = {"id": "u1", "name": "Staff", "company_id": "c1"}
LIVE = {"id": "w1", "name": "W", "active": True}


async def test_rule_other_users_disable_only_an_empty_wallet(monkeypatch):
    for confirm in (False, True):
        exc, saved = await _toggle_as(monkeypatch, STAFF, LIVE, 4200.0, confirm)
        assert exc.status_code == 409 and "remaining cash" in exc.detail and not saved
    active, saved = await _toggle_as(monkeypatch, STAFF, LIVE, 0.0)
    assert active is False and saved == {"active": False, "audit": "disable"}


async def test_rule_other_users_cannot_enable_a_wallet_that_holds_cash(monkeypatch):
    exc, saved = await _toggle_as(monkeypatch, STAFF, {**LIVE, "active": False}, 4200.0)
    assert exc.status_code == 409 and "only the Owner or Super Admin" in exc.detail and not saved
    active, saved = await _toggle_as(monkeypatch, STAFF, {**LIVE, "active": False}, 0.0)
    assert active is True and saved["audit"] == "enable"


async def test_rule_owner_and_super_admin_need_the_confirmation_only_when_cash_is_inside(monkeypatch):
    for boss in ({**STAFF, "is_owner": True}, {**STAFF, "is_super_admin": True}):
        exc, saved = await _toggle_as(monkeypatch, boss, LIVE, 4200.0)
        assert exc.status_code == 409 and exc.detail.startswith("This wallet holds ₹4,200.00") and not saved
        active, saved = await _toggle_as(monkeypatch, boss, LIVE, 4200.0, True)
        assert active is False and saved["active"] is False
        active, _ = await _toggle_as(monkeypatch, boss, LIVE, 0.0)
        assert active is False
        active, _ = await _toggle_as(monkeypatch, boss, {**LIVE, "active": False}, 4200.0)
        assert active is True
        exc, saved = await _toggle_as(monkeypatch, boss, {**LIVE, "is_factory_cash": True}, 0.0, True)
        assert exc.status_code == 409 and "Factory Cash Wallet cannot be disabled" in exc.detail and not saved
