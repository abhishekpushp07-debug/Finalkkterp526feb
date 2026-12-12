"""Guide 4.2.1 samples (ST7301 / WA2606, Jaanch and reads only — nothing is saved): a Jaanch answer for the 6 older forms that had none
(so all 13 have one) and a Report check whose register had nothing to compare (`nothing_to_compare`)."""
import sys

sys.path.insert(0, "/app/backend/tests/owner_app_v4")

import guide_v42 as v42  # noqa: E402
import probe  # noqa: E402
import prove_jaanch  # noqa: E402

SWITCH = "/api/labour-register/direct-bill"
OLDER = ["challan", "bill", "payment", "govt-receipt", "p2-deal", "p2-receipt"]


def samples() -> None:
    for key in OLDER:
        v = {**prove_jaanch.values_for("ST7301", key)}
        for day in ("challan_date", "bill_date", "receipt_date", "deal_date"):
            if day in v:
                v[day] = v42.DAY
        v.update({k: "Sample Jaanch" for k in ("remarks", "notes") if k in v})
        if "company_challan_no" in v:
            v["company_challan_no"] = "SAMPLE-01"
        if "cheque_no" in v:
            v["cheque_no"] = "SAMPLE01"
        if key == "bill":   # the Owner's "direct New Bill" switch is off: the website's own refusal, then (switch on for one call) the filled preview
            v42.whole("create.bill.jaanch-switch-off", {"values": v, "answer": probe.post("ST7301", f"{v42.DOOR}/create/bill/jaanch", {"values": v}).json()})
            assert probe.post("ST7301", SWITCH, {"on": True}, method="PUT").status_code == 200
            try:
                v42.whole("create.bill.jaanch", {"values": v, "answer": v42.jaanch(key, v)})
            finally:
                assert probe.post("ST7301", SWITCH, {"on": False}, method="PUT").status_code == 200
            continue
        v42.whole(f"create.{key}.jaanch", {"values": v, "answer": v42.jaanch(key, v)})
    empty = probe.get("WA2606", f"{v42.DOOR}/check/register.labour").json()
    assert empty.get("nothing_to_compare") and not empty.get("ok"), empty
    v42.whole("check-register.nothing-to-compare", empty)


if __name__ == "__main__":
    samples()
