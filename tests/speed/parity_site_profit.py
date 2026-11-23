"""Per-site profit: the one-pass reader must give exactly what the oracle-per-site path gives.
    python parity_site_profit.py real     -> every company of the app database (read-only)
    python parity_site_profit.py random   -> randomised made-up companies
Both paths are run in-process (flag SITE_PROFIT_ONE_PASS_V1 off / on) for owners and for site-restricted users.

"random" never touches the app database: the whole process is pointed at a separate scratch database
(<DB_NAME>_parity_scratch). A made-up company is written there once per seed and kept for the next run;
this script deletes nothing and drops nothing. Real loans are only READ from the app database, to copy genuine contracts."""
import asyncio
import logging
import os
import random
import sys
import uuid
from pathlib import Path

from dotenv import dotenv_values

MODE = sys.argv[1] if len(sys.argv) > 1 else "real"
APP_DB = os.environ.get("DB_NAME") or dotenv_values(Path("/app/backend/.env"))["DB_NAME"]
SCRATCH_DB = f"{APP_DB}_parity_scratch"
if MODE == "random":
    os.environ["DB_NAME"] = SCRATCH_DB   # set before the app code is imported: every read and write below goes to the scratch database

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
logging.disable(logging.CRITICAL)
from deps import raw_db  # noqa: E402
import feature_flags  # noqa: E402
from access_control.report_reader import report_context, scoped_profit_by_site  # noqa: E402
from payment_mirrors import CASH_MIRROR_MODULES  # noqa: E402

assert raw_db.name == (SCRATCH_DB if MODE == "random" else APP_DB)
FLAG = "SITE_PROFIT_ONE_PASS_V1"
GENERATOR = "v2"   # change when seed() changes, so an older made-up company is never mistaken for the new one
RANGES = [(None, None), ("2026-04-01", "2026-11-23"), ("2025-11-23", "2026-11-23"), ("2026-10-01", "2026-10-31"),
          ("2026-01-01", None), (None, "2026-06-30"), ("2026-02-01", "2026-02-01")]
SEEDED = ["sites", "govt_receipts", "other_income", "fd_income", "bills", "payments", "expenses", "salary_slips", "salary_payments",
          "loans_v2", "loan_disbursements_v2", "loan_payments_v2", "loan_rate_events", "loan_interest_overrides", "loan_schedule_v2",
          "bg_expenses", "roznamcha_expenses", "p2_deals", "p2_expenses", "fd_cash_movements", "pc_entries"]


def uid(rng=None):
    return str(uuid.UUID(int=rng.getrandbits(128), version=4)) if rng else str(uuid.uuid4())


async def both(company_id, user, date_from, date_to, direct=False):
    """direct=True asks for EVERY site of the company under the user's context (no site list from the caller),
    so each source's own access filter is what keeps a restricted user's other sites at zero."""
    from profit_engine import calculate_profit_by_site
    token = report_context.set({"user": user, "requested": None, "cutoff": None})
    try:
        answers = []
        for state in ("DISABLED", "ENABLED"):
            feature_flags.FLAG_REGISTRY[FLAG] = (state, *feature_flags.FLAG_REGISTRY[FLAG][1:])
            try:
                answers.append(await (calculate_profit_by_site(company_id, date_from=date_from, date_to=date_to) if direct
                                      else scoped_profit_by_site(company_id, date_from=date_from, date_to=date_to)))
            except Exception as error:  # the two paths must also fail alike
                answers.append(f"{type(error).__name__}: {getattr(error, 'detail', error)}")
        return answers
    finally:
        report_context.reset(token)


def differences(old, new):
    if isinstance(old, str) or isinstance(new, str):
        return [] if old == new else [f"{old!r} -> {new!r}"]
    if [r["site_id"] for r in old] != [r["site_id"] for r in new]:
        return ["site order differs"]
    return [f"{a['site_name']}.{k}: {a[k]!r} -> {b.get(k)!r}" for a, b in zip(old, new) for k in a if a[k] != b.get(k) or list(a) != list(b)]


async def compare(company_id, label):
    sites = [s["id"] for s in await raw_db.sites.find({"company_id": company_id}, {"_id": 0, "id": 1}).to_list(None)]
    users = [("owner", {"company_id": company_id, "is_owner": True})]
    rng = random.Random(company_id)
    for size in (1, 2, max(1, len(sites) // 2)):
        if len(sites) >= size:
            users.append((f"staff of {size} site(s)", {"company_id": company_id, "is_owner": False, "is_admin": False,
                                                        "assigned_site_ids": rng.sample(sites, size)}))
    bad = checked = money_rows = 0
    refused = set()
    for who, user in users:
        for date_from, date_to in RANGES:
            for direct in (False, True):
                old, new = await both(company_id, user, date_from, date_to, direct)
                checked += 1
                if isinstance(old, str):
                    refused.add(old)
                else:
                    money_rows += sum(1 for r in old if r["total_revenue"] or r["total_expense"])
                found = differences(old, new)
                if found:
                    bad += 1
                    print(f"  DIFFERENT {label} | {who} | {date_from}..{date_to}{' | all sites asked' if direct else ''}\n      " + "\n      ".join(found[:8]))
    print(f"{label:<44} sites={len(sites):<3} comparisons={checked:<3} rows-with-money={money_rows:<5} {'same' if not bad else f'{bad} DIFFERENT'}")
    for message in sorted(refused):
        print(f"      note: both paths refused alike -> {message[:150]}")
    return bad


def day(rng):
    return f"{rng.choice([2025, 2026])}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"


def amount(rng):
    return rng.choice([round(rng.uniform(1, 90000), 2), round(rng.uniform(1, 900), 2), float(rng.randint(1, 50000)), -round(rng.uniform(1, 5000), 2), 0.1, 0.2, 0.07])


async def seed(seed_no):
    """Write one made-up company into the scratch database, once. A later run finds it and reuses it."""
    assert raw_db.name == SCRATCH_DB and raw_db.name != APP_DB
    cid = f"parity-{GENERATOR}-seed-{seed_no}"
    if await raw_db.sites.count_documents({"company_id": cid}):
        return cid, {name: await raw_db[name].count_documents({"company_id": cid}) for name in SEEDED}
    rng = random.Random(seed_no)
    uid = lambda: globals()["uid"](rng)  # noqa: E731
    sites = [{"id": uid(), "company_id": cid, "name": f"Site {i:02d}", "is_office": i == 0, "status": rng.choice(["active", "active", "inactive"]),
              "project_id": rng.choice([None, "p1", "p2"])} for i in range(14)]
    ids = [s["id"] for s in sites]
    place = lambda: rng.choice(ids + [None, "", "site-of-nobody"])  # noqa: E731
    docs = {name: [] for name in SEEDED}
    docs["sites"] = sites
    for _ in range(260):
        gross = amount(rng)
        row = {"id": uid(), "company_id": cid, "site_id": place(), "receipt_date": day(rng), "gross_amount": gross,
               "net_amount": round(gross * 0.8, 2), "tds_deduction": round(gross * 0.02, 2), "gst_deduction": round(gross * 0.02, 2),
               "retention_deduction": round(gross * 0.1, 2), "other_deduction": round(gross * 0.06, 2),
               "record_type": rng.choice(["original", "collection", "collection_reversal", None])}
        for field in rng.sample(["tds_deduction", "gst_deduction", "retention_deduction", "other_deduction", "record_type"], rng.randint(0, 2)):
            row.pop(field)
        docs["govt_receipts"].append(row)
    for _ in range(160):
        docs["other_income"].append({"id": uid(), "company_id": cid, "site_id": place(), "income_date": day(rng), "total_amount": amount(rng),
                                     "auto_source": rng.choice([None, "fd_interest"])})
        docs["fd_income"].append({"id": uid(), "company_id": cid, "site_id": place(), "income_date": day(rng), "amount": amount(rng)})
        docs["bg_expenses"].append({"id": uid(), "company_id": cid, "site_id": place(), "expense_date": day(rng), "amount": amount(rng)})
        docs["fd_cash_movements"].append({"id": uid(), "company_id": cid, "site_id": place(), "movement_date": day(rng),
                                          **({"principal_loss": amount(rng)} if rng.random() < 0.6 else {})})
        docs["pc_entries"].append({"id": uid(), "company_id": cid, "site_id": place(), "pc_date": day(rng), "amount": amount(rng),
                                   "checked_status": rng.choice(["unchecked", "checked", "rejected"])})
    for _ in range(700):
        bill = {"id": uid(), "company_id": cid, "site_id": place(), "bill_date": day(rng), "party_id": uid(),
                "bill_type": rng.choice(["supplier", "labour", "site_transfer_bill", "subcontract", None]), "total_amount": amount(rng)}
        if rng.random() < 0.7:
            bill["grand_total"] = round(bill["total_amount"] * 1.18, 2)
        if bill["bill_type"] is None and rng.random() < 0.5:
            bill.pop("bill_type")
        docs["bills"].append(bill)
        pay = {"id": uid(), "company_id": cid, "site_id": place(), "payment_date": day(rng), "amount": amount(rng), "party_id": uid(),
               "party_type": rng.choice(["supplier", "labour", "staff", "lender", "government", "individual", None]),
               "source_module": rng.choice([None, None, None, "wallet_spend", *CASH_MIRROR_MODULES]),
               "cost_basis": rng.choice([None, None, "liability_settlement"]), "is_cash": rng.choice([True, False, None]),
               "source_expense_id": rng.choice([None, "", uid()])}
        for field in rng.sample(["party_type", "source_module", "cost_basis", "is_cash"], rng.randint(0, 2)):
            pay.pop(field)
        docs["payments"].append(pay)
        docs["expenses"].append({"id": uid(), "company_id": cid, "site_id": place(), "expense_date": day(rng), "amount": amount(rng),
                                 "expense_type": rng.choice(["salary", "general", None]), "category": rng.choice(["Fuel", "Food", "Repair", None])})
        wallet = {"id": uid(), "company_id": cid, "site_id": place(), "amount": amount(rng), "party_id": rng.choice([None, "", uid()]),
                  "entry_date": day(rng), "expense_date": day(rng)}
        for field in rng.sample(["party_id", "entry_date", "expense_date"], rng.randint(0, 2)):
            wallet.pop(field)
        docs["roznamcha_expenses"].append(wallet)
    for _ in range(220):
        parts = rng.sample(ids, rng.randint(0, 3))
        cost = abs(amount(rng)) + 100
        shares = [{"site_id": sid, "allocation_pct": round(100 / len(parts), 2), "cost": round(cost / len(parts), 2)} for sid in parts]
        if shares and rng.random() < 0.1:
            shares[0].pop("cost")
        version = rng.choice([2, 2, 1, None])
        slip = {"id": uid(), "company_id": cid, "staff_id": uid(), "staff_name": "S", "salary_date": day(rng), "salary_cost": cost, "site_costs": shares,
                **({"financial_contract_version": version} if version else {})}
        docs["salary_slips"].append(slip)
        for _ in range(rng.randint(0, 2)):
            paid = rng.choice([None, 2, 1])
            docs["salary_payments"].append({"id": uid(), "company_id": cid, "slip_id": rng.choice([slip["id"], slip["id"], uid()]), "staff_id": slip["staff_id"],
                                            "amount": round(cost / 2, 2), "payment_date": day(rng), **({"financial_contract_version": paid} if paid else {})})
    for _ in range(60):
        deal = {"id": uid(), "company_id": cid, "office_site_id": rng.choice(ids[:4] + [None]), "site_id": rng.choice(ids), "deal_date": day(rng),
                "status": rng.choice(["OPEN", "CLOSED", "CANCELLED"]), "commission_amount": amount(rng)}
        docs["p2_deals"].append(deal)
        for _ in range(rng.choice([0, 0, 1, 2, 3])):
            docs["p2_expenses"].append({"id": uid(), "company_id": cid, "p2_deal_id": deal["id"], "expense_date": day(rng), "amount": amount(rng)})
    # Real loans of this database, copied under new ids so the dated-interest engine runs on genuine contracts.
    children = ["loan_disbursements_v2", "loan_payments_v2", "loan_rate_events", "loan_interest_overrides", "loan_schedule_v2"]
    app_db = raw_db.client[APP_DB]   # read-only use
    for loan in await app_db.loans_v2.find({}, {"_id": 0}).sort("id", 1).to_list(None):
        kids = {name: await app_db[name].find({"loan_id": loan["id"]}, {"_id": 0}).sort("id", 1).to_list(None) for name in children}
        for _ in range(9):
            copy = {**loan, "id": uid(), "company_id": cid, "site_id": rng.choice(ids + [None]), "status": rng.choice(["active", "active", "closed"])}
            docs["loans_v2"].append(copy)
            renamed = {kid["id"]: uid() for name in children for kid in kids[name]}
            for name in children:
                for kid in kids[name]:
                    row = {**kid, "id": renamed[kid["id"]], "company_id": cid, "loan_id": copy["id"]}
                    for link in ("linked_schedule_id", "schedule_id", "reverses_payment_id"):   # keep the copy's own cross references whole
                        if row.get(link):
                            row[link] = renamed.get(row[link], row[link])
                    docs[name].append(row)
    for name in [n for n in SEEDED if n != "sites"] + ["sites"]:   # sites last: their presence marks a complete company
        if docs[name]:
            await raw_db[name].insert_many([dict(r) for r in docs[name]])
    return cid, {name: len(rows) for name, rows in docs.items()}


async def main():
    bad = 0
    if MODE == "real":
        for company in await raw_db.companies.find({}, {"_id": 0, "id": 1, "name": 1}).to_list(None):
            bad += await compare(company["id"], f"real: {company.get('name', '')[:36]}")
    elif MODE == "random":
        for seed_no in (20261123, 20261124, 20261125):
            cid, counts = await seed(seed_no)
            print(f"{cid} in {raw_db.name}: " + ", ".join(f"{k}={v}" for k, v in counts.items() if v))
            bad += await compare(cid, cid)
    else:
        sys.exit("use: parity_site_profit.py real | random")
    print("\nALL SAME" if not bad else f"\n{bad} COMPARISON(S) DIFFERENT")
    return bad


if __name__ == "__main__":
    sys.exit(1 if asyncio.run(main()) else 0)
