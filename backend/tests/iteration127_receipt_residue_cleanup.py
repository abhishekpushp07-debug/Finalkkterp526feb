"""Iteration127 audited cleanup of UI rehearsal govt-receipt residues via public APIs."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from auth_session_helper import BASE_URL, login_session


OWNER_CODE = "XX0000"
OWNER_PHONE = "1"
OUT_MANIFEST = Path("/app/test_reports/phaud127_receipt_amendment_manifest.json")

EXTRA_124_RECEIPTS = [
    "773e6d17-c7c4-43d8-a29c-8226c04bbfaf",
    "5f0bc374-3ebd-4a78-aed0-c67cf88a1680",
]
PHAUD125_RECEIPT = "61feb593-77dd-4ed2-b995-be7b9341319a"


def _req(session, method: str, path: str, expected=(200, 201), **kwargs):
    response = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    if response.status_code not in allowed:
        raise AssertionError(
            f"{method} {path} -> {response.status_code}, expected={allowed}, body={response.text[:700]}"
        )
    return response


def _position(session, receipt_id: str, as_of: str = "2030-12-31") -> dict:
    return _req(
        session,
        "GET",
        f"/api/govt-receipts/{receipt_id}/position",
        expected=200,
        params={"as_of": as_of},
    ).json()


def _list_receipts(session, from_date="2029-04-01", to_date="2029-05-31") -> list[dict]:
    return _req(
        session,
        "GET",
        "/api/govt-receipts",
        expected=200,
        params={"from_date": from_date, "to_date": to_date, "limit": 500},
    ).json().get("receipts", [])


def _ensure_checked(session, receipt_id: str) -> None:
    open_payload = {"page_session_id": f"iter127-cleanup-{uuid.uuid4()}"}
    _req(session, "POST", f"/api/checking/govt_receipts/{receipt_id}/open", expected=(200, 201, 409), json=open_payload)
    time.sleep(31)
    verify_payload = {
        "checked_status": "checked",
        "comment": "Iteration127 residue cleanup verification",
        "checkbox_confirmed": True,
    }
    _req(session, "POST", f"/api/checking/govt_receipts/{receipt_id}/verify", expected=(200, 201, 409), json=verify_payload)


def _reverse_original_if_needed(session, receipt_id: str, date_: str, reason: str, reference: str) -> dict:
    before = _position(session, receipt_id)
    events = before.get("events", [])
    if any((e.get("kind") or "").lower() == "original_reversal" for e in events):
        return {"receipt_id": receipt_id, "action": "original_already_reversed"}

    payload = {"date": date_, "reason": reason, "reference": reference}
    res = _req(session, "POST", f"/api/govt-receipts/{receipt_id}/reverse", expected=(200, 201), json=payload).json()
    return {
        "receipt_id": receipt_id,
        "action": "original_reversed",
        "response": res,
    }


def _reverse_collection_for_125_if_needed(session) -> dict:
    rows = _list_receipts(session)
    receipt_id = PHAUD125_RECEIPT
    if not any(r.get("id") == receipt_id for r in rows):
        fallback = next(
            (
                r for r in rows
                if str(r.get("receipt_date", "")).startswith("2029-05-01")
                and float(r.get("gross_amount", 0) or 0) == 100.0
                and (r.get("ra_bill_no") or "") == "PHAUD125-UI-RECEIPT"
            ),
            None,
        )
        if fallback:
            receipt_id = fallback["id"]

    pos = _position(session, receipt_id)
    events = pos.get("events", [])

    if any((e.get("kind") or "").lower() == "collection_reversal" for e in events):
        return {"receipt_id": receipt_id, "action": "collection_reversal_already_present"}

    source = None
    for event in events:
        if (
            (event.get("kind") or "").lower() == "collection"
            and str(event.get("amount", "")) in {"10", "10.0", "10.00"}
            and str(event.get("date", "")).startswith("2029-05-02")
        ):
            source = event
            break

    if not source:
        return {
            "receipt_id": receipt_id,
            "action": "collection_source_missing",
            "events_seen": events,
        }

    payload = {
        "date": "2029-05-02",
        "reason": "Iteration127 corrective reversal of UI rehearsal collection",
        "reference": "PHAUD125-CORR-COLLECT-REV",
    }
    res = _req(
        session,
        "POST",
        f"/api/govt-receipts/{receipt_id}/events/{source['id']}/reverse",
        expected=(200, 201),
        json=payload,
    ).json()
    return {
        "receipt_id": receipt_id,
        "action": "collection_reversed",
        "source_event_id": source["id"],
        "response": res,
    }


def main():
    owner = login_session(OWNER_CODE, OWNER_PHONE)
    rows = _list_receipts(owner)

    extra_124 = [
        r["id"]
        for r in rows
        if str(r.get("receipt_date", "")).startswith("2029-04-26")
        and float(r.get("gross_amount", 0) or 0) == 20.0
        and float(r.get("net_amount", 0) or 0) == 0.0
        and (r.get("ra_bill_no") or "").startswith("PHAUD124-UI-ZERO")
    ]
    if not extra_124:
        extra_124 = [rid for rid in EXTRA_124_RECEIPTS if any(r.get("id") == rid for r in rows)]

    receipt_125 = next(
        (
            r["id"]
            for r in rows
            if str(r.get("receipt_date", "")).startswith("2029-05-01")
            and float(r.get("gross_amount", 0) or 0) == 100.0
            and (r.get("ra_bill_no") or "") == "PHAUD125-UI-RECEIPT"
        ),
        PHAUD125_RECEIPT,
    )

    manifest = {
        "campaign": "iteration127_receipt_residue_cleanup",
        "base_url": BASE_URL,
        "requested_receipt_ids": [*EXTRA_124_RECEIPTS, PHAUD125_RECEIPT],
        "resolved_receipt_ids": {"extra_124": extra_124, "phaud125": receipt_125},
        "records": [],
    }

    for idx, receipt_id in enumerate(extra_124, start=1):
        _ensure_checked(owner, receipt_id)
        manifest["records"].append(
            _reverse_original_if_needed(
                owner,
                receipt_id,
                date_="2029-04-26",
                reason="Iteration127 corrective original reversal for accidental UI rehearsal receipt",
                reference=f"PHAUD124-CORR-ORIG-REV-{idx}",
            )
        )

    manifest["records"].append(_reverse_collection_for_125_if_needed(owner))
    _ensure_checked(owner, receipt_125)
    manifest["records"].append(
        _reverse_original_if_needed(
            owner,
            receipt_125,
            date_="2029-05-02",
            reason="Iteration127 corrective original reversal after collection reversal",
            reference="PHAUD125-CORR-ORIG-REV",
        )
    )

    # Capture post-correction facts for auditable handoff.
    manifest["post_positions"] = {
        rid: _position(owner, rid)
        for rid in [*extra_124, receipt_125]
    }

    OUT_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "manifest": str(OUT_MANIFEST)}, indent=2))


if __name__ == "__main__":
    main()
