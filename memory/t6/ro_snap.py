"""Read-only GET snapshot of the system-master screens (complete companies only) + master counts of EVERY company.
python ro_snap.py <label>   |   python ro_snap.py --diff a b"""
import json
import sys
import uuid

sys.path.insert(0, "/app/backend/tests/owner_app_v4")
import probe  # noqa: E402

FULL = ("ST7301", "WA2606", "FU1750", "JO2026")
PATHS = ["/api/party-types", "/api/bill-types", "/api/payment-types", "/api/payment-types?include_inactive=true", "/api/masters/bg-purposes",
         "/api/fd-bg/purposes", "/api/access-control/roles", "/api/masters/expense-categories", "/api/masters/expense-categories?include_inactive=true",
         "/api/daily-kharch/options", "/api/tax-office?head=income_tax", "/api/tax-office?head=gst", "/api/checking/pending?light=true",
         "/api/reports/operations/approval-workflow", "/api/simple-reports/company/total-party-dues"]
COUNTED = ("party_types", "parties", "bill_types", "payment_types", "bg_purposes", "roles", "expense_categories", "checking_settings")


def counts() -> dict:
    out = {}
    for c in probe.db.companies.find({}, {"_id": 0, "id": 1, "code": 1}):
        out[c["code"]] = {k: probe.db[k].count_documents({"company_id": c["id"]}) for k in COUNTED}
        out[c["code"]]["tax_office_parties"] = probe.db.parties.count_documents(
            {"id": {"$in": [str(uuid.uuid5(uuid.NAMESPACE_URL, f"sitepe-tax-office:{c['id']}:{h}")) for h in ("income_tax", "gst")]}})
    return out


def snap(label: str) -> None:
    before = counts()
    out = {}
    for code in FULL:
        for path in PATHS:
            r = probe.get(code, path)
            out[f"{code} {path}"] = [r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:200]]
    json.dump({"answers": out, "counts_before": before, "counts_after": counts()}, open(f"/app/memory/t6/ro_{label}.json", "w"), sort_keys=True, default=str)
    print(label, len(out), "answers; counts moved during the snapshot:", {k: v for k, v in counts().items() if v != before[k]})


def drop_times(value: object) -> object:
    if isinstance(value, dict):
        return {k: drop_times(v) for k, v in value.items() if k not in ("generated_at", "as_of_time", "checked_at", "server_time")}
    return [drop_times(v) for v in value] if isinstance(value, list) else value


def diff(a: str, b: str) -> None:
    old, new = (json.load(open(f"/app/memory/t6/ro_{x}.json")) for x in (a, b))
    moved = [k for k in old["answers"] if drop_times(old["answers"][k]) != drop_times(new["answers"].get(k))]
    print("answers differ:", moved)
    print("counts differ:", {k: (old["counts_after"][k], v) for k, v in new["counts_before"].items() if v != old["counts_after"].get(k)})


if __name__ == "__main__":
    diff(sys.argv[2], sys.argv[3]) if sys.argv[1] == "--diff" else snap(sys.argv[1])
