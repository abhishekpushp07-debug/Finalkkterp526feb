"""Disposable mutation run in /tmp/audit/env1: own mongod 27019, own server 8032, copied code. Never touches the preview DB or /app code."""
import json
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

MUT = Path("/tmp/audit/env1")
BACK = MUT / "backend"
OUT = Path("/app/memory/test_audit/data/mutants")
OUT.mkdir(exist_ok=True)
M = re.compile(r"BAD\s+(\d+)")
URI = "mongodb://127.0.0.1:27019"   # the separate scratch mongod (own process, own disk), never the preview database

MUTANTS = [
    ("M01", "salary net ignores deductions", "routers/salary_v2.py", "    total_ded = component_total(deductions)\n    net = round(gross - total_ded, 2)", "    total_ded = component_total(deductions)\n    net = round(gross, 2)",
     ["test_salary_v2_p1.py", "test_salary_correct_slip_iter323.py", "test_salary_options_iter321.py", "canonical_verification/test_batch16_salary_oracle.py", "owner_app_v4/check_p2_slip_carry.py"]),
    ("M02", "invoice discount not subtracted from grand total", "transaction_validation.py", "grand = subtotal - discount + charges + gst + line_tax", "grand = subtotal + charges + gst + line_tax",
     ["test_pricing_tracking_iter262.py", "test_iteration15_features.py", "test_qa_full_harness.py", "test_phase3_to_6.py", "test_launch_certification.py", "test_erp_features.py"]),
    ("M03", "line GST divided by 1000 instead of 100", "transaction_validation.py", "tax = money(amount * Decimal(str(line.tax_percent)) / 100)", "tax = money(amount * Decimal(str(line.tax_percent)) / 1000)",
     ["test_pricing_tracking_iter262.py", "test_iteration15_features.py", "test_qa_full_harness.py", "test_phase3_to_6.py", "test_launch_certification.py", "test_erp_features.py"]),
    ("M04", "maker can check his own entry", "maker_checker.py", "    if user.get(\"id\") in makers(doc or {}):\n        raise HTTPException(403, MESSAGE)", "    return None",
     ["test_check_rules_api_iter279.py", "test_check_from_report_iter277.py", "test_p28_wallet_checking.py", "test_phase2_write_mode_iter248.py", "test_step3_4_5_checking_intent.py"]),
    ("M05", "Reject / Flag without a reason accepted", "routers/transactions.py", "raise HTTPException(status_code=400, detail=\"Please add a reason\")", "pass",
     ["test_check_rules_api_iter279.py", "test_checking_module.py", "test_checking_verification_ux.py", "test_step3_4_5_checking_intent.py"]),
    ("M06", "Emergency Lock lets signed-in sessions through", "emergency_lock.py", "    if row and row.get(\"locked\"):\n        raise blank()\n    if row and int", "    if row and int",
     ["test_owner_app_p3.py", "owner_app_v4/check_p2_ceo_lock.py", "test_owner_app_p3_agent.py"]),
    ("M07", "site-limited people see every site", "transaction_queries.py", "restricted = allowed and not (user.get(\"is_owner\") or user.get(\"is_admin\"))", "restricted = False",
     ["test_govt_receipt_site_limit_iter298.py", "test_p10_iter296.py", "test_lean_audit_scope_iter419.py", "test_p12_site_scope_iter410.py", "test_step7a_backend_isolation.py"]),
    ("M08", "Bills list loses its company filter", "routers/transactions.py", "    query = {\"company_id\": user[\"company_id\"], **site_scope(user, site_id)}\n    if search and search.strip(): query.update(await search_filter(\"bills\"",
     "    query = {**site_scope(user, site_id)}\n    if search and search.strip(): query.update(await search_filter(\"bills\"",
     ["test_step7a_backend_isolation.py", "test_cursor_pagination_contract.py", "test_qa_full_harness.py", "test_iteration142_readonly_effects_and_isolation.py"]),
    ("M09", "same save key with different values replays the old save", "business_commands/service.py", "            if prior[\"payload_hash\"] != digest:\n                raise HTTPException(409, \"This save key was already used for different values\")\n", "",
     ["test_opening_edit_iter380.py", "test_ca_book_iter264.py", "owner_app_v4/check_p2_refund_key.py", "owner_app_v4/check_g5_masters_phone.py", "test_iteration113_business_command_rollback.py"]),
    ("M10", "stock may go below zero", "stock_service.py", "    if delta < 0:\n        query[\"quantity\"] = {\"$gte\": -delta}\n", "",
     ["test_full_erp_iteration28.py", "test_site_transfer_v2_iteration29.py", "test_inventory_module.py", "test_stock_transfer_iteration31.py"]),
    ("M11", "PIN lock after 6 wrong tries instead of 5", "user_pin.py", "TRIES, FIRST_LOCK_MINUTES, LONGEST_LOCK_MINUTES = 5, 15, 24 * 60", "TRIES, FIRST_LOCK_MINUTES, LONGEST_LOCK_MINUTES = 6, 15, 24 * 60",
     ["test_sign_in_pin_iter257.py", "test_pin_wallet_security_iter257.py", "test_login_bcrypt_iter276.py", "test_iteration103_auth_signup_regression.py", "test_auth_no_password.py"]),
    ("M12", "Real Stock Status item filter matches by name again", "routers/real_stock_status.py", None, None,
     ["owner_app_v4/check_g5_exact_item.py", "test_party_purchases_iter259.py", "test_low_stock_card_iter336.py", "/app/memory/test_audit/guard_report_check.py"]),
    ("M13", "stock value overstated by 10% (website and phone alike)", "routers/real_stock_status.py", "        item_stock[key][\"total_value\"] += val\n", "        item_stock[key][\"total_value\"] += val * 1.1\n",
     ["owner_app_v4/check_g5_exact_item.py", "test_low_stock_card_iter336.py", "/app/memory/test_audit/guard_report_check.py", "owner_app_v4/check_g5_phase0.py"]),
    ("M14", "paise rounding cuts down instead of half-up", "transaction_validation.py", "return Decimal(str(value)).quantize(Decimal(\"0.01\"), rounding=ROUND_HALF_UP)", "return Decimal(str(value)).quantize(Decimal(\"0.01\"), rounding=\"ROUND_DOWN\")",
     ["test_pricing_tracking_iter262.py", "test_payment_tds_save_iter306.py", "test_qa_full_harness.py", "test_launch_certification.py"]),
    ("M15", "old session still works after the PIN changed", "deps.py", "    if int(payload.get(\"pv\") or 0) != int(user.get(\"pin_version\") or 0):", "    if False:",
     ["test_sign_in_pin_iter257.py", "test_pin_wallet_security_iter257.py", "test_owner_app_p3.py"]),
    ("M16", "central permission gate lets everyone in", "access_control/guard.py", "if not user.get(\"is_super_admin\") and (policy.get(\"review_required\") or key not in user.get(\"permission_keys\", [])):", "if False:",
     ["test_rejected_expenses_iter369.py", "test_phase2_section_access_iter250.py", "test_lean_perm_reports_iter421.py", "test_p10_iter296.py", "test_govt_receipt_site_limit_iter298.py"]),
]


def sh(cmd, timeout=600):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)


def fresh():
    assert URI.endswith(":27019")
    """Scratch DB back to the same starting copy, scratch server restarted (no state carried between runs)."""
    r = sh("/tmp/audit/env1/fresh.sh", 300)
    assert "up after" in r.stdout, r.stdout + r.stderr


def run_one(path, tag):
    p = Path(path) if path.startswith("/") else BACK / "tests" / path
    name = p.stem
    t0 = time.time()
    if p.name.startswith("test_") and "def test_" in p.read_text():
        xml = Path("/tmp/audit/xml") / f"{tag}__{name}.xml"
        xml.parent.mkdir(parents=True, exist_ok=True)
        try:
            r = sh(f"/tmp/audit/env1/run.sh timeout 420 /root/.venv/bin/python -m pytest {p} -q -p no:cacheprovider -o addopts= --junitxml={xml}", 460)
        except subprocess.TimeoutExpired:
            return {"file": path, "kind": "pytest", "secs": round(time.time() - t0), "timeout": True, "tests": {}}
        tests = {}
        if xml.exists():
            for case in ET.parse(xml).getroot().iter("testcase"):
                state = "passed"
                for child in case:
                    if child.tag in ("failure", "error"):
                        state = "failed"
                    elif child.tag == "skipped":
                        state = "skipped"
                tests[f"{case.get('classname')}::{case.get('name')}"] = state
        return {"file": path, "kind": "pytest", "secs": round(time.time() - t0), "exit": r.returncode, "tests": tests, "tail": r.stdout[-300:]}
    try:
        r = sh(f"/tmp/audit/env1/run.sh timeout 420 /root/.venv/bin/python {p}", 460)
    except subprocess.TimeoutExpired:
        return {"file": path, "kind": "script", "secs": round(time.time() - t0), "timeout": True, "tests": {}}
    bad = M.findall(r.stdout)
    ok = r.returncode == 0 and (not bad or bad[-1] == "0")
    return {"file": path, "kind": "script", "secs": round(time.time() - t0), "exit": r.returncode,
            "tests": {name: "passed" if ok else "failed"}, "tail": (r.stdout + r.stderr)[-600:]}


def run_set(files, tag):
    fresh()
    return [run_one(f, tag) for f in files]


def apply(file, old, new):
    p = BACK / file
    keep = Path("/tmp/audit/orig") / file
    keep.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(p, keep)
    text = p.read_text()
    assert text.count(old) == 1, f"{file}: mutation site found {text.count(old)} times"
    p.write_text(text.replace(old, new))


def restore(file):
    shutil.copy(Path("/tmp/audit/orig") / file, BACK / file)


def verdict(base, mutant):
    killed, lost, same = [], [], 0
    for b, m in zip(base, mutant):
        for test, state in b["tests"].items():
            now = m["tests"].get(test, "missing")
            if state == "passed" and now != "passed":
                killed.append(f"{b['file']}::{test} -> {now}")
            elif state == "passed":
                same += 1
            elif state != "passed" and now == "passed":
                lost.append(test)
    return killed, same


def main(ids):
    for mid, title, file, old, new, guards in MUTANTS:
        if ids and mid not in ids:
            continue
        if old is None:
            old, new = M12_SITE
        t0 = time.time()
        base = run_set(guards, f"{mid}_base")
        apply(file, old, new)
        try:
            mutant = run_set(guards, f"{mid}_mut")
        finally:
            restore(file)
        killed, same = verdict(base, mutant)
        passed_base = sum(1 for b in base for s in b["tests"].values() if s == "passed")
        res = {"id": mid, "title": title, "file": file, "guardians": guards, "baseline_passed": passed_base,
               "baseline": [{k: v for k, v in b.items() if k != "tests"} | {"counts": count(b["tests"])} for b in base],
               "mutant": [{k: v for k, v in m.items() if k != "tests"} | {"counts": count(m["tests"])} for m in mutant],
               "killed_by": killed, "still_passing": same, "verdict": "KILLED" if killed else "SURVIVED", "secs": round(time.time() - t0)}
        (OUT / f"{mid}.json").write_text(json.dumps(res, indent=1))
        print(mid, res["verdict"], len(killed), "of", passed_base, "baseline-passing tests failed;", res["secs"], "s", flush=True)
    fresh()


def count(tests):
    c = {}
    for s in tests.values():
        c[s] = c.get(s, 0) + 1
    return c


M12_SITE = ("""    def picked(row_item_id, row_name):""", """    def picked(row_item_id, row_name):
        return not i_ids or row_item_id in i_ids or row_name in {item_map.get(x, {}).get("name", "") for x in i_ids}

    def _unused(row_item_id, row_name):""")

if __name__ == "__main__":
    main(sys.argv[1:])
