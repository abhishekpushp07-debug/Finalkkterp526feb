"""Owner plan 12 (Morning Control Email): up to 3 owner addresses, each confirmed by its own link, then one mail a day at
7 AM IST with only Control Desk counts, a stop link in every mail. In-process, preview company WA2606 (fictional);
the mail service is replaced by a recorder, so no real mail leaves and no email credit is used."""
import os
import re
import sys

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import morning_mail  # noqa: E402
import owner_mail  # noqa: E402
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

CODE, OWNER, CHECKER = "WA2606", "9111102606", "9111102607"
SITE = {"Origin": "https://t", "Host": "t"}
MAILS = [f"t277m{i}@example.com" for i in range(4)]


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


@pytest.fixture(scope="module")
def w(loop):
    sent = []

    async def recorder(*, to, subject, html):
        owner_mail._assert_safe_email(subject, html)     # the real safety gate still runs on every mail
        sent.append({"to": to, "subject": subject, "html": html})
        return f"fake-{len(sent)}"

    async def heads():
        cid = (await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1}))["id"]
        await raw_db.morning_mail_recipients.delete_many({"company_id": cid, "email": {"$in": MAILS}})   # this test's own rows only
        await raw_db.owner_mail_log.delete_many({"company_id": cid, "kind": {"$in": ["morning", "morning_test", "morning_confirm"]}, "to": {"$in": MAILS}})
        out = {"cid": cid, "sent": sent}
        for name, phone in (("owner", OWNER), ("checker", CHECKER)):
            u = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
            out[name] = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
        out["anon"] = {}
        return out
    async def clean():
        await raw_db.morning_mail_recipients.delete_many({"email": {"$in": MAILS}})   # this test's own fictional rows only
        await raw_db.owner_mail_log.delete_many({"to": {"$in": MAILS}})

    real, cap = owner_mail.send_email, morning_mail.MAX_ADDRESSES
    owner_mail.send_email = recorder
    data = loop.run_until_complete(heads())
    others = loop.run_until_complete(raw_db.morning_mail_recipients.count_documents(
        {"company_id": data["cid"], "status": {"$in": morning_mail.LIVE}, "email": {"$nin": MAILS}}))
    morning_mail.MAX_ADDRESSES = cap + others          # addresses someone else left live do not take this test's 3 slots
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)
    data["call"] = lambda who, method, path, **kw: loop.run_until_complete(
        client.request(method, "/api" + path, headers={**data[who], **kw.pop("extra", {})}, **kw))
    data["run"] = loop.run_until_complete
    try:
        yield data
    finally:
        owner_mail.send_email, morning_mail.MAX_ADDRESSES = real, cap
        loop.run_until_complete(clean())               # a failed run never leaves a live address for the real 7 AM cron
        loop.run_until_complete(client.aclose())


def token_in(html, path):
    return re.search(rf"{path}\?t=([A-Za-z0-9_\-]+)", html).group(1)


def test_only_the_owner_sees_the_setting(w):
    assert w["call"]("owner", "GET", "/morning-mail").status_code == 200
    assert w["call"]("checker", "GET", "/morning-mail").status_code == 403
    assert w["call"]("anon", "GET", "/morning-mail").status_code == 401


def test_add_sends_a_confirm_link_and_no_daily_mail_before_confirm(w):
    assert w["call"]("owner", "POST", "/morning-mail/recipients", json={"email": MAILS[0]}).status_code == 400   # no app address
    r = w["call"]("owner", "POST", "/morning-mail/recipients", json={"email": MAILS[0]}, extra=SITE)
    assert r.status_code == 200 and r.json()["sent"], r.text
    mail = w["sent"][-1]
    assert mail["to"] == MAILS[0] and "/morning-mail/confirm?t=" in mail["html"]
    assert w["call"]("owner", "POST", "/morning-mail/recipients", json={"email": MAILS[0]}, extra=SITE).status_code == 409
    before = len(w["sent"])
    w["run"](morning_mail.send_company(w["cid"], morning_mail.today()))
    assert len(w["sent"]) == before                       # pending address gets nothing
    w["confirm"] = token_in(mail["html"], "/morning-mail/confirm")


def test_confirm_link_works_once(w):
    assert w["call"]("anon", "POST", "/morning-mail/confirm", json={"token": "x" * 40}).status_code == 404
    ok = w["call"]("anon", "POST", "/morning-mail/confirm", json={"token": w["confirm"]})
    assert ok.status_code == 200 and "***@example.com" in ok.json()["email"], ok.text
    again = w["call"]("anon", "POST", "/morning-mail/confirm", json={"token": w["confirm"]})
    assert again.status_code == 409 and "pehle hi" in again.json()["detail"]
    people = {p["email"]: p["status"] for p in w["call"]("owner", "GET", "/morning-mail").json()["recipients"]}
    assert people[MAILS[0]] == "active"


def test_at_most_three_live_addresses(w):
    for m in MAILS[1:3]:
        assert w["call"]("owner", "POST", "/morning-mail/recipients", json={"email": m}, extra=SITE).status_code == 200
    full = w["call"]("owner", "POST", "/morning-mail/recipients", json={"email": MAILS[3]}, extra=SITE)
    assert full.status_code == 409 and str(morning_mail.MAX_ADDRESSES) in full.json()["detail"]
    assert w["call"]("owner", "POST", "/morning-mail/recipients/remove", json={"email": MAILS[2]}).status_code == 200
    assert w["call"]("owner", "POST", "/morning-mail/recipients", json={"email": MAILS[3]}, extra=SITE).status_code == 200


def test_daily_mail_once_counts_only_and_a_stop_link(w):
    day = morning_mail.today()
    before = len(w["sent"])
    w["run"](morning_mail.run_morning())
    daily = [m for m in w["sent"][before:] if m["to"] == MAILS[0]]
    assert len(daily) == 1 and all(m["to"] == MAILS[0] for m in w["sent"][before:])   # only the confirmed address
    html = daily[0]["html"]
    for card in ("Waiting for a decision", "Waiting for checker", "Waiting 30+ days", "Rejected, not corrected", "Exceptions", "Checked this year",
                 "Open Control Desk", "Yeh email band karo", "Amber alert"):
        assert card in html, card
    assert "https://t/reports" in html and ("laal alert" in html)
    w["run"](morning_mail.run_morning())
    assert len([m for m in w["sent"][before:] if m["to"] == MAILS[0]]) == 1   # a repeated cron never mails twice
    log = w["run"](raw_db.owner_mail_log.find_one({"_id": f"morning:{w['cid']}:{day}:{MAILS[0]}"}, {"_id": 0, "status": 1}))
    assert log["status"] == "sent"
    w["stop"] = token_in(html, "/morning-mail/stop")


def test_test_mail_and_its_one_minute_gap(w):
    r = w["call"]("owner", "POST", "/morning-mail/test")
    assert r.status_code == 200 and MAILS[0] in r.json()["message"], r.text
    assert w["call"]("owner", "POST", "/morning-mail/test").status_code == 429
    assert w["call"]("checker", "POST", "/morning-mail/test").status_code == 403


def test_stop_link_from_any_mail_stops_it(w):
    ok = w["call"]("anon", "POST", "/morning-mail/stop", json={"token": w["stop"]})   # the daily mail's link, after a newer test mail
    assert ok.status_code == 200, ok.text
    people = {p["email"]: p["status"] for p in w["call"]("owner", "GET", "/morning-mail").json()["recipients"]}
    assert people[MAILS[0]] == "stopped"
    before = len(w["sent"])
    w["run"](morning_mail.send_company(w["cid"], "2099-01-01"))
    assert len(w["sent"]) == before                       # stopped: no more mail

