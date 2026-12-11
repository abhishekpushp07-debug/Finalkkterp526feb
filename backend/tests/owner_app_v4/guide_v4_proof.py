"""Guide v4 proof (read-only): the Report check of the 13 new registers in the two write-allowed test companies, into 04-MILAAN.md and
samples/check-results.json; and the v4 samples (Create menu + every form, one Jaanch, Checking list) from the wallet test company.
No company other than ST7301 / WA2606 is touched; nothing is saved (Jaanch is undone by the website's own journal)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tools")

import owner_app_guide as guide  # noqa: E402
import probe  # noqa: E402

from owner_app import registry  # noqa: E402

DOOR = "/api/owner-app/v1"
OUT = Path("/app/docs/owner-app")
COMPANIES = [("ST7301", "Test company S (Owner)"), ("WA2606", "Test company W, wallet (Owner)")]
NEW = [r for r in registry.REPORTS if r.startswith("register.") or r == "stock-ledger"]
MARK = "## v4 — naye 13 register"


def proof():
    saved = OUT / "samples" / "check-results.json"
    results = json.loads(saved.read_text())
    lines = [MARK, "", f"Dono test companies (jahan test likhna mana nahi) me har naye register ka Report check, {guide.today()}.", ""]
    bad = 0
    for code, name in COMPANIES:
        lines += [f"### {name}", ""]
        for rid in NEW:
            r = probe.get(code, f"{DOOR}/check/{rid}")
            body = r.json()
            report = (body.get("reports") or [body])[0] if r.status_code == 200 else None
            if not report:
                lines += [f"- `{rid}`: check nahi chala ({r.status_code} {body.get('detail')})"]
                bad += 1
                continue
            checks = report.get("checks") or []
            good = sum(1 for c in checks if c["ok"])
            bad += len(checks) - good
            results[rid] = [x for x in results.get(rid, []) if x[0] != name] + [[name, good, len(checks), guide.today()]]
            lines += [f"#### {report['report']['name']} (`{rid}`) — khuli: {'haan' if report.get('opens') else 'nahi'}", "",
                      "| Jaanch | Pehla number | Doosra number | Nateeja |", "|---|---:|---:|---|",
                      *[f"| {c['name']} | {c['left']} | {c['right']} | {'OK' if c['ok'] else '**FARQ**'} |" for c in checks], ""]
    saved.write_text(json.dumps(results, indent=1) + "\n")
    milaan = (OUT / "04-MILAAN.md").read_text()
    milaan = milaan.split("\n" + MARK)[0].rstrip("\n")
    (OUT / "04-MILAAN.md").write_text(guide.clean(milaan + "\n\n" + "\n".join(lines)) + "\n")
    return bad


def samples():
    code = "WA2606"
    write = lambda name, body: (OUT / "samples" / f"{name}.json").write_text(guide.clean(json.dumps(guide.trim(body, 40), indent=1, ensure_ascii=False)) + "\n")
    write("create", probe.get(code, f"{DOOR}/create").json())
    for t in probe.get(code, f"{DOOR}/create").json()["types"]:
        write(f"create.{t['key']}", probe.get(code, f"{DOOR}/create/{t['key']}").json())
    cats = probe.get(code, f"{DOOR}/create/daily-kharch/options/categories").json()["options"]
    wallets = probe.get(code, f"{DOOR}/create/daily-kharch/options/wallets").json()["options"]
    site = probe.get(code, f"{DOOR}/lists/sites").json()["items"][0]["id"]
    values = {"wallet_id": wallets[0]["id"], "paid_to": "Sample", "site_id": site, "kharch_category_id": cats[0]["id"], "amount": 120.5, "remarks": "Sample Jaanch"}
    write("create.daily-kharch.jaanch", probe.post(code, f"{DOOR}/create/daily-kharch/jaanch", {"values": values}).json())
    write("create.daily-kharch.jaanch-errors", probe.post(code, f"{DOOR}/create/daily-kharch/jaanch", {"values": {**values, "amount": 0, "remarks": ""}}).json())
    listing = probe.get(code, f"{DOOR}/checking?limit=3").json()
    write("checking-list", listing)


if __name__ == "__main__":
    samples()
    print("FARQ / not run:", proof())
