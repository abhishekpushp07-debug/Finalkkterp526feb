from __future__ import annotations

import json

from auth_session_helper import BASE_URL, login_session


TARGETS = {
    "773e6d17-c7c4-43d8-a29c-8226c04bbfaf",
    "5f0bc374-3ebd-4a78-aed0-c67cf88a1680",
    "61feb593-77dd-4ed2-b995-be7b9341319a",
}


def main():
    s = login_session("XX0000", "1")
    out = {}
    r = s.get(
        f"{BASE_URL}/api/govt-receipts",
        params={"from_date": "2029-04-01", "to_date": "2029-05-31", "limit": 500},
        timeout=120,
    )
    out["list_status"] = r.status_code
    body = r.json()
    receipts = body.get("receipts", [])
    matched = []
    by_amount = []
    for rec in receipts:
        rid = rec.get("id")
        source = rec.get("source_receipt_id")
        if rid in TARGETS or source in TARGETS:
            matched.append(rec)
        if str(rec.get("receipt_date", "")).startswith(("2029-04-26", "2029-05-01", "2029-05-02")):
            by_amount.append({
                "id": rec.get("id"),
                "source_receipt_id": rec.get("source_receipt_id"),
                "receipt_date": rec.get("receipt_date"),
                "gross_amount": rec.get("gross_amount"),
                "retention_deduction": rec.get("retention_deduction"),
                "net_amount": rec.get("net_amount"),
                "checked_status": rec.get("checked_status"),
                "status": rec.get("status"),
                "ra_bill_no": rec.get("ra_bill_no"),
                "cheque_no": rec.get("cheque_no"),
            })
    out["matched_rows"] = matched
    out["dated_candidates"] = by_amount
    out["all_ids_sample"] = [x.get("id") for x in receipts[:20]]
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
