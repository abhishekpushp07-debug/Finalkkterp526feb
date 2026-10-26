import json
from pathlib import Path

import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST = Path("/app/test_reports/phase1_connected/phase1v112_manifest.json")


def req(s, method, path, expected, **kwargs):
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    if r.status_code not in exp:
        raise RuntimeError(f"{method} {path} => {r.status_code}, expected {exp}, body={r.text[:500]}")
    return r


def login(code, phone):
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={"company_code": code, "phone": phone}, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"login failed: {r.status_code} {r.text[:300]}")
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    return s


def main():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    s = login("XX0000", "1")

    source_site = data["site_a"]["id"]
    dest_site = data["site_b"]["id"]
    item = data["item_transfer"]
    unit = data["unit_symbol"]

    transfer = req(
        s,
        "POST",
        "/api/site-transfers",
        (200, 201),
        json={
            "transfer_date": "2026-02-28",
            "source_site_id": source_site,
            "destination_site_id": dest_site,
            "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": unit, "quantity": 1}],
            "remarks": "PH1V112 UI transfer fixture",
        },
    ).json()["transfer"]
    transfer_id = transfer["id"]
    req(s, "POST", f"/api/site-transfers/{transfer_id}/approve", 200, json={})
    req(s, "POST", f"/api/site-transfers/{transfer_id}/dispatch", 200, json={})

    consumption = req(
        s,
        "POST",
        "/api/inventory/consumption",
        (200, 201),
        json={
            "consumption_date": "2026-02-28",
            "site_id": dest_site,
            "items": [{"item_id": item["id"], "item_name": item["name"], "unit": unit, "quantity": 1}],
            "remarks": "PH1V112 UI consumption fixture",
        },
    ).json()["consumption"]

    data["ui_transfer_id"] = transfer_id
    data["ui_consumption_id"] = consumption["id"]
    MANIFEST.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(json.dumps({"ui_transfer_id": transfer_id, "ui_consumption_id": consumption["id"]}, indent=2))


if __name__ == "__main__":
    main()
