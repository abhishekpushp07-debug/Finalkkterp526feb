"""R-BUG-510: one worked answer for each of the Naye 25 reports (5.2) and the Aur kaam 30 (5.5), for the App Agent:
docs/owner-app/samples/naye/<report>.json and samples/aur/<report>.json.
Read only, from the test company ST7301 as its Owner; a paged table is asked with limit=3 (its page stays true), any other keeps 3 rows, and anything that looks like a phone or account
number is masked (the guide carries no phone / account number). Run: cd /app/backend && python3 tools/naye_samples.py"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

from owner_app import first50, registry

OUT = Path("/app/docs/owner-app/samples/naye")
API = next(line.split("=", 1)[1].strip() for line in Path("/app/frontend/.env").read_text().splitlines() if line.startswith("REACT_APP_BACKEND_URL"))
LONG = re.compile(r"\d{9,18}")
PICK = {"quick.people.transactions": {"party_types": "supplier"}}   # the website asks for a party type or parties first (`either`)


def masked(value: object) -> object:
    if isinstance(value, dict):
        return {k: masked(v) for k, v in value.items()}
    if isinstance(value, list):
        return [masked(v) for v in value]
    return LONG.sub(lambda m: "X" * len(m.group()), value) if isinstance(value, str) else value


def trimmed(value: object) -> object:
    """Every table: its first 3 rows (its Total stays); entity cards: the first 2; any long pick list: its first 5; every tile stays."""
    if isinstance(value, list):
        return [trimmed(v) for v in value]
    if not isinstance(value, dict):
        return value
    out = {k: trimmed(v) for k, v in value.items()}
    if out.get("type") == "table" and len(out.get("rows") or []) > 3 and "after" not in (out.get("page") or {}):   # R-BUG-586: a cut table says so; limit=3 paged; a cursor page stays whole
        out["rows"], out["_sample"] = out["rows"][:3], f"Namoone me pehli 3 lines; asli jawab me {len(out['rows'])} lines thi"
    for key, most in (("entities", 2), ("options", 5)):   # R-BUG-598: tiles / facts stay whole
        if isinstance(out.get(key), list):
            out[key] = out[key][:most]
    return out


def main() -> None:
    session = login_session("ST7301", "9111107301")
    made = {}
    for ids, out, version in ((first50.NEW_25, OUT, "5.4.2"), (first50.NEW_30, OUT.parent / "aur", "5.5.0")):   # 5.5: the Aur kaam 30 in samples/aur
        out.mkdir(parents=True, exist_ok=True)
        for report_id in ids:
            ask = {**PICK.get(report_id, {}), **({"limit": 3} if any(f["key"] == "limit" for f in registry.find(report_id)["filters"]) else {})}
            reply = session.get(f"{API}/api/owner-app/v1/reports/{report_id}", params=ask, timeout=120)
            body = reply.json() if reply.headers.get("content-type", "").startswith("application/json") else {"detail": reply.text[:200]}
            asked = "&".join(f"{k}={v}" for k, v in ask.items())
            sample = {"_note": f"{version}: GET /api/owner-app/v1/reports/{report_id}{'?' + asked if asked else ''} (baaki bina filter), test company ST7301", "request": ask,
                      "status": reply.status_code, **masked(trimmed(body))}
            (out / f"{report_id}.json").write_text(json.dumps(sample, ensure_ascii=False, indent=1) + "\n")
            made[report_id] = reply.status_code
    print(len(made), {k: v for k, v in made.items() if v != 200} or "all 200")


if __name__ == "__main__":
    main()
