"""Adds the route policies of the pipeline v4 door endpoints (kind self: the website address each one calls decides the right). Idempotent."""
import json
from pathlib import Path

FILE = Path("/app/backend/access_control/route_policies.json")
NOTE = ("Owner plan 2026-12-11 (owner app 'धर्म' pipeline v4: Create, photos, Checking). The handler calls the website's own address inside the server "
        "with the person's own sign-in (Create = the website's own save path with the app's save key; Jaanch = the same save, undone), so that address's "
        "own right decides. No new right.")
ROUTES = [
    ("GET", "/api/owner-app/v1/create", "create_menu"), ("GET", "/api/owner-app/v1/create/{key}", "create_form"),
    ("GET", "/api/owner-app/v1/create/{key}/options/{name}", "create_options"), ("POST", "/api/owner-app/v1/create/{key}/jaanch", "create_check"),
    ("POST", "/api/owner-app/v1/create/{key}", "create_save"),
    ("GET", "/api/owner-app/v1/photos/{kind}/{entry_id}", "photo_list"), ("POST", "/api/owner-app/v1/photos/{kind}/{entry_id}", "photo_start"),
    ("PUT", "/api/owner-app/v1/photos/uploads/{upload_id}/{index}", "photo_part"),
    ("POST", "/api/owner-app/v1/photos/uploads/{upload_id}/complete", "photo_finish"),
    ("GET", "/api/owner-app/v1/photos/{kind}/{entry_id}/{file_id}/{variant}", "photo_file"),
    ("GET", "/api/owner-app/v1/checking", "checking_list"), ("GET", "/api/owner-app/v1/checking/{module}/{entry_id}", "checking_entry"),
    ("POST", "/api/owner-app/v1/checking/{module}/{entry_id}/open", "checking_open"),
    ("POST", "/api/owner-app/v1/checking/{module}/{entry_id}", "checking_decide"),
    ("GET", "/api/owner-app/v1/checking/{module}/{entry_id}/photos", "checking_photos"),
    ("GET", "/api/owner-app/v1/checking/{module}/{entry_id}/photos/{file_id}/{variant}", "checking_photo_file"),
    ("GET", "/api/owner-app/v1/entries/{module}/{entry_id}", "entry_page"), ("GET", "/api/owner-app/v1/reports/{report_id}/files/{fmt}", "report_file"),
]


def main():
    policies = json.loads(FILE.read_text())
    added = 0
    wanted = {f"{m} {p}" for m, p, _ in ROUTES}
    for key in [k for k, v in policies.items() if v.get("note") == NOTE and k not in wanted]:
        policies.pop(key)   # an address of this plan that was renamed before it ever shipped
    for method, path, name in ROUTES:
        key = f"{method} {path}"
        want = {"kind": "self", "endpoint": f"routers.owner_app.{name}", "note": NOTE}
        if policies.get(key) != want:
            policies[key] = want
            added += 1
    FILE.write_text(json.dumps(policies, indent=1, ensure_ascii=False))
    print("added", added)


if __name__ == "__main__":
    main()
