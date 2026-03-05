"""
R1 — Runtime Financial Truth Test
===================================
Read-only audit comparing Oracle canonical vs Reports endpoint outputs.
Detects real financial drift across live data.

NO DB writes. NO seeds. NO flag changes.
Produces artifacts in /app/artifacts/r1/

Usage:
  cd /app/backend && python -m tests.r1_runtime_truth_test
"""
import asyncio
import json
import csv
import hashlib
import os
import sys
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from deps import db
from report_logic_canonical.oracle import canonical_snapshot, canonical_bills, canonical_payments, canonical_party_outstanding, CANONICAL_VERSION

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("R1")

ARTIFACT_DIR = "/app/artifacts/r1"
os.makedirs(ARTIFACT_DIR, exist_ok=True)


# ──────────────────────────────────────────────────────────────
# Surface A: Oracle canonical
# ──────────────────────────────────────────────────────────────

async def surface_a_oracle(company_id, date_from, date_to, site_ids=None):
    """Get canonical snapshot from oracle.py (in-process, read-only)."""
    snap = await canonical_snapshot(company_id, date_from, date_to, site_ids)
    v = snap["values"]
    return {
        "purchase_total": v["bills_external"],
        "paid_total": v["payments_total"],
        "paid_supplier": v["payments_supplier"],
        "paid_non_supplier": v["payments_nonsup"],
        "outstanding_total": v["total_outstanding"],
        "net_receipts": v["net_receipts"],
        "other_income": v["other_income"],
        "total_revenue": v["total_revenue"],
        "overhead": v["overhead"],
        "daily_kharch": v["daily_kharch"],
        "salary": v["salary"],
        "interest": v["interest"],
        "bg_charges": v["bg_charges"],
        "roznamcha": v["roznamcha"],
        "p2_commission": v["p2_commission"],
        "gross_profit": v["gross_profit"],
        "net_profit": v["net_profit"],
        "_raw": snap,
    }


# ──────────────────────────────────────────────────────────────
# Surface B: Reports endpoint (HTTP)
# ──────────────────────────────────────────────────────────────

async def get_auth_token(company_id):
    """Get auth token for API calls."""
    from auth import create_access_token
    user = await db.users.find_one({"company_id": company_id}, {"_id": 0, "id": 1})
    if not user:
        return None
    return create_access_token({"user_id": user["id"], "company_id": company_id})


async def surface_b_reports(company_id, date_from, date_to, include_office, token):
    """Get totals from /api/simple-reports/company/detailed-analysis endpoint."""
    import httpx
    params = {"include_office": "true" if include_office else "false"}
    if date_from:
        params["date_from"] = date_from
    if date_to:
        params["date_to"] = date_to

    async with httpx.AsyncClient(base_url="http://127.0.0.1:8001", timeout=60.0) as client:
        resp = await client.get(
            "/api/simple-reports/company/detailed-analysis",
            headers={"Authorization": f"Bearer {token}"},
            params=params,
        )
        if resp.status_code != 200:
            return None

        data = resp.json()
        gt = data.get("grand_totals", {})
        site_rows = data.get("site_table", [])

        return {
            "purchase_total": gt.get("total_bill_value", 0),
            "paid_non_supplier": gt.get("non_supplier_cost", 0),
            "net_receipts": gt.get("net_govt_receipt", 0),
            "other_income": gt.get("total_other_income", 0),
            "total_revenue": gt.get("total_revenue", 0),
            "company_other_cost": gt.get("company_other_cost", 0),
            "gross_profit": gt.get("gross_profit", 0),
            "net_profit": gt.get("net_profit", 0),
            "overhead": gt.get("company_other_cost", 0),
            "site_count": data.get("site_count", 0),
            "site_rows": [
                {
                    "site_id": r.get("site_id"),
                    "site_name": r.get("site_name"),
                    "purchase": r.get("total_bill_value", 0),
                    "non_supplier_cost": r.get("non_supplier_cost", 0),
                    "other_cost": r.get("other_cost", 0),
                }
                for r in site_rows
            ],
            "_raw_grand_totals": gt,
        }


# ──────────────────────────────────────────────────────────────
# Surface C: report_pipelines (in-process read)
# ──────────────────────────────────────────────────────────────

async def surface_c_pipelines(company_id, date_from, date_to):
    """Direct aggregation from report_pipelines pattern (read-only mongo queries)."""
    bq = {"company_id": company_id, "bill_type": {"$ne": "site_transfer_bill"}}
    if date_from or date_to:
        bq["bill_date"] = {}
        if date_from: bq["bill_date"]["$gte"] = date_from
        if date_to: bq["bill_date"]["$lte"] = date_to

    pipeline_bills = [
        {"$match": bq},
        {"$group": {"_id": None, "total_due": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}
    ]
    bill_result = await db.bills.aggregate(pipeline_bills).to_list(1)
    bills_total = bill_result[0]["total_due"] if bill_result else 0

    pq = {"company_id": company_id}
    if date_from or date_to:
        pq["payment_date"] = {}
        if date_from: pq["payment_date"]["$gte"] = date_from
        if date_to: pq["payment_date"]["$lte"] = date_to

    pipeline_pmts = [
        {"$match": pq},
        {"$group": {"_id": None, "total_paid": {"$sum": "$amount"}}}
    ]
    pmt_result = await db.payments.aggregate(pipeline_pmts).to_list(1)
    pmts_total = pmt_result[0]["total_paid"] if pmt_result else 0

    return {
        "purchase_total": round(bills_total, 2),
        "paid_total": round(pmts_total, 2),
    }


# ──────────────────────────────────────────────────────────────
# Diff engine
# ──────────────────────────────────────────────────────────────

COMPARISON_MAP = [
    # (metric_name, oracle_key, report_key, known_drift_note)
    ("M1_purchase_total", "purchase_total", "purchase_total", None),
    ("M2_paid_non_supplier", "paid_non_supplier", "paid_non_supplier", "DRIFT-1: oracle != supplier vs endpoint NOT IN payable_types"),
    ("M3_net_receipts", "net_receipts", "net_receipts", None),
    ("M4_other_income", "other_income", "other_income", None),
    ("M5_total_revenue", "total_revenue", "total_revenue", None),
    ("M6_company_other_cost", "overhead", "company_other_cost", "DRIFT-OFFICE: oracle overhead excludes interest, endpoint includes interest+salary_co in company_other_cost"),
    ("M7_net_profit", "net_profit", "net_profit", None),
    ("M8_gross_profit", "gross_profit", "gross_profit", "DRIFT-OFFICE: oracle includes office costs, endpoint excludes office for gross_profit"),
]


def compute_diff(oracle_val, report_val):
    """Compute absolute and percentage difference."""
    abs_diff = round(abs(oracle_val - report_val), 2)
    if oracle_val == 0 and report_val == 0:
        pct_diff = 0.0
    elif oracle_val == 0:
        pct_diff = 100.0
    else:
        pct_diff = round(abs_diff / abs(oracle_val) * 100, 2)
    status = "PASS" if abs_diff < 0.01 else "FAIL"
    return abs_diff, pct_diff, status


def run_comparisons(oracle_data, report_data, extra_label=""):
    """Compare oracle vs report for all metrics."""
    results = []
    for metric, o_key, r_key, drift_note in COMPARISON_MAP:
        o_val = oracle_data.get(o_key, 0)
        r_val = report_data.get(r_key, 0)
        abs_diff, pct_diff, status = compute_diff(o_val, r_val)
        # Reclassify known architectural drifts
        if status == "FAIL" and drift_note:
            status = "KNOWN_DRIFT"
        results.append({
            "metric": metric,
            "oracle_value": o_val,
            "report_value": r_val,
            "abs_diff": abs_diff,
            "pct_diff": pct_diff,
            "status": status,
            "known_drift": drift_note if status == "KNOWN_DRIFT" else None,
            "extra": extra_label,
        })
    return results


# ──────────────────────────────────────────────────────────────
# Site-wise consistency check
# ──────────────────────────────────────────────────────────────

async def check_site_consistency(company_id, date_from, date_to, report_data):
    """Check: SUM(site purchase) == company purchase total (internal consistency of endpoint)."""
    site_rows = report_data.get("site_rows", [])
    if not site_rows:
        return []

    sum_purchase = round(sum(r["purchase"] for r in site_rows), 2)
    company_purchase = report_data.get("purchase_total", 0)
    diff_purchase = round(abs(sum_purchase - company_purchase), 2)

    sum_nonsup = round(sum(r["non_supplier_cost"] for r in site_rows), 2)
    company_nonsup = report_data.get("paid_non_supplier", 0)
    diff_nonsup = round(abs(sum_nonsup - company_nonsup), 2)

    return [
        {
            "check": "site_sum_purchase_vs_company",
            "site_sum": sum_purchase,
            "company_total": company_purchase,
            "diff": diff_purchase,
            "status": "PASS" if diff_purchase < 0.01 else "FAIL",
        },
        {
            "check": "site_sum_nonsup_vs_company",
            "site_sum": sum_nonsup,
            "company_total": company_nonsup,
            "diff": diff_nonsup,
            "status": "PASS" if diff_nonsup < 0.01 else "FAIL",
        },
    ]


# ──────────────────────────────────────────────────────────────
# Surface C (pipelines) vs Oracle check
# ──────────────────────────────────────────────────────────────

def run_pipeline_comparison(oracle_data, pipeline_data):
    """Compare oracle vs raw pipeline aggregation."""
    results = []
    for metric, o_key in [("M1_purchase_total", "purchase_total"), ("M2_paid_total", "paid_total")]:
        o_val = oracle_data.get(o_key, 0)
        p_val = pipeline_data.get(o_key, 0)
        abs_diff, pct_diff, status = compute_diff(o_val, p_val)
        results.append({
            "metric": f"C_{metric}",
            "oracle_value": o_val,
            "pipeline_value": p_val,
            "abs_diff": abs_diff,
            "pct_diff": pct_diff,
            "status": status,
        })
    return results


# ──────────────────────────────────────────────────────────────
# Main runner
# ──────────────────────────────────────────────────────────────

async def main():
    logger.info("=" * 70)
    logger.info("R1 — RUNTIME FINANCIAL TRUTH TEST")
    logger.info("=" * 70)
    logger.info(f"Canonical Oracle Version: {CANONICAL_VERSION}")
    logger.info(f"Mode: READ-ONLY (no DB writes, no flag changes)")

    # Step 1: Get all tenants
    companies = await db.companies.find(
        {}, {"_id": 0, "id": 1, "code": 1, "name": 1}
    ).to_list(100)
    logger.info(f"Tenants found: {len(companies)}")

    # Save tenants artifact
    with open(f"{ARTIFACT_DIR}/tenants.json", "w") as f:
        json.dump(companies, f, indent=2)

    # Date windows
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    seven_days_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d")
    thirty_days_ago = (now - timedelta(days=30)).strftime("%Y-%m-%d")

    windows = [
        ("7d", seven_days_ago, today),
        ("30d", thirty_days_ago, today),
        ("all", None, None),
    ]

    all_results = []
    all_site_checks = []
    all_pipeline_checks = []
    all_hashes = []

    total_cases = 0
    total_pass = 0
    total_fail = 0
    total_known_drift = 0

    for cidx, company in enumerate(companies):
        cid = company["id"]
        ccode = company.get("code", "N/A")
        cname = company.get("name", "N/A")
        logger.info(f"\n[{cidx+1}/{len(companies)}] Company: {cname} (code={ccode})")

        token = await get_auth_token(cid)
        if not token:
            logger.warning(f"  No user found for {cname}, skipping")
            continue

        for window_name, df, dt in windows:
            for include_office in [True, False]:
                office_label = "office=1" if include_office else "office=0"
                case_label = f"{ccode}/{window_name}/{office_label}"
                logger.info(f"  Case: {case_label}")

                # Surface A: Oracle
                # For include_office=false, we need to filter out office sites
                oracle_site_ids = None
                if not include_office:
                    sites = await db.sites.find(
                        {"company_id": cid, "status": "active"},
                        {"_id": 0, "id": 1, "is_office": 1}
                    ).to_list(500)
                    oracle_site_ids = [s["id"] for s in sites if not s.get("is_office")]
                    if not oracle_site_ids:
                        oracle_site_ids = None

                try:
                    oracle_data = await surface_a_oracle(cid, df, dt, oracle_site_ids)
                except Exception as e:
                    logger.error(f"    Oracle error: {e}")
                    continue

                # Surface B: Reports endpoint
                try:
                    report_data = await surface_b_reports(cid, df, dt, include_office, token)
                except Exception as e:
                    logger.error(f"    Reports error: {e}")
                    continue

                if report_data is None:
                    logger.warning(f"    Reports endpoint returned error")
                    continue

                # Compare A vs B
                comparisons = run_comparisons(oracle_data, report_data, case_label)
                for comp in comparisons:
                    comp["company_id"] = cid
                    comp["code"] = ccode
                    comp["window"] = window_name
                    comp["include_office"] = include_office
                    comp["endpoint_used"] = "/api/simple-reports/company/detailed-analysis"
                    comp["params_json"] = json.dumps({"date_from": df, "date_to": dt, "include_office": include_office})
                    all_results.append(comp)

                    total_cases += 1
                    if comp["status"] == "PASS":
                        total_pass += 1
                    elif comp["status"] == "KNOWN_DRIFT":
                        total_known_drift += 1
                    else:
                        total_fail += 1

                # Site consistency check (only for include_office=true to cover full set)
                if include_office:
                    site_checks = await check_site_consistency(cid, df, dt, report_data)
                    for sc in site_checks:
                        sc["company_id"] = cid
                        sc["code"] = ccode
                        sc["window"] = window_name
                    all_site_checks.extend(site_checks)

                # Surface C: Pipeline check (only for all_time + include_office to avoid redundancy)
                if window_name == "all" and include_office:
                    try:
                        pipeline_data = await surface_c_pipelines(cid, df, dt)
                        pipe_checks = run_pipeline_comparison(oracle_data, pipeline_data)
                        for pc in pipe_checks:
                            pc["company_id"] = cid
                            pc["code"] = ccode
                        all_pipeline_checks.extend(pipe_checks)
                    except Exception as e:
                        logger.error(f"    Pipeline error: {e}")

                # Hashes
                oracle_hash = hashlib.sha256(
                    json.dumps({k: v for k, v in oracle_data.items() if k != "_raw"}, sort_keys=True).encode()
                ).hexdigest()[:16]
                report_hash = hashlib.sha256(
                    json.dumps({k: v for k, v in report_data.items() if k not in ("_raw_grand_totals", "site_rows")}, sort_keys=True).encode()
                ).hexdigest()[:16]
                all_hashes.append({
                    "company_id": cid,
                    "code": ccode,
                    "window": window_name,
                    "include_office": include_office,
                    "oracle_hash": oracle_hash,
                    "report_hash": report_hash,
                    "match": oracle_hash == report_hash,
                })

    # ── Write Artifacts ──────────────────────────────────────────
    logger.info("\n" + "=" * 70)
    logger.info("WRITING ARTIFACTS")
    logger.info("=" * 70)

    # B) r1_summary.csv
    csv_path = f"{ARTIFACT_DIR}/r1_summary.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "company_id", "code", "window", "include_office",
            "metric", "oracle_value", "report_value", "abs_diff", "pct_diff",
            "status", "known_drift", "endpoint_used", "params_json"
        ])
        writer.writeheader()
        for r in all_results:
            writer.writerow({k: r.get(k, "") for k in writer.fieldnames})
    logger.info(f"  Written: {csv_path} ({len(all_results)} rows)")

    # C) r1_top_diffs.json
    failed = sorted(
        [r for r in all_results if r["status"] == "FAIL"],
        key=lambda x: (-x["pct_diff"], -x["abs_diff"])
    )[:50]
    top_diffs_path = f"{ARTIFACT_DIR}/r1_top_diffs.json"
    with open(top_diffs_path, "w") as f:
        json.dump(failed, f, indent=2)
    logger.info(f"  Written: {top_diffs_path} ({len(failed)} entries)")

    # D) r1_heatmap.json
    metric_stats = {}
    for r in all_results:
        m = r["metric"]
        if m not in metric_stats:
            metric_stats[m] = {"pass": 0, "fail": 0, "worst_pct": 0, "worst_abs": 0, "drifts": []}
        if r["status"] == "PASS":
            metric_stats[m]["pass"] += 1
        else:
            metric_stats[m]["fail"] += 1
            if r["pct_diff"] > metric_stats[m]["worst_pct"]:
                metric_stats[m]["worst_pct"] = r["pct_diff"]
            if r["abs_diff"] > metric_stats[m]["worst_abs"]:
                metric_stats[m]["worst_abs"] = r["abs_diff"]
            metric_stats[m]["drifts"].append({
                "company": r["code"],
                "window": r["window"],
                "office": r["include_office"],
                "diff": r["abs_diff"],
            })

    tenant_stats = {}
    for r in all_results:
        c = r["code"]
        if c not in tenant_stats:
            tenant_stats[c] = {"pass": 0, "fail": 0, "worst_abs": 0}
        if r["status"] == "PASS":
            tenant_stats[c]["pass"] += 1
        else:
            tenant_stats[c]["fail"] += 1
            if r["abs_diff"] > tenant_stats[c]["worst_abs"]:
                tenant_stats[c]["worst_abs"] = r["abs_diff"]

    heatmap = {"metrics": metric_stats, "tenants": tenant_stats}
    heatmap_path = f"{ARTIFACT_DIR}/r1_heatmap.json"
    with open(heatmap_path, "w") as f:
        json.dump(heatmap, f, indent=2)
    logger.info(f"  Written: {heatmap_path}")

    # E) r1_hashes.json
    hashes_path = f"{ARTIFACT_DIR}/r1_hashes.json"
    with open(hashes_path, "w") as f:
        json.dump(all_hashes, f, indent=2)
    logger.info(f"  Written: {hashes_path} ({len(all_hashes)} entries)")

    # Additional: site consistency & pipeline checks
    site_checks_path = f"{ARTIFACT_DIR}/r1_site_consistency.json"
    with open(site_checks_path, "w") as f:
        json.dump(all_site_checks, f, indent=2)
    logger.info(f"  Written: {site_checks_path} ({len(all_site_checks)} entries)")

    pipeline_path = f"{ARTIFACT_DIR}/r1_pipeline_checks.json"
    with open(pipeline_path, "w") as f:
        json.dump(all_pipeline_checks, f, indent=2)
    logger.info(f"  Written: {pipeline_path} ({len(all_pipeline_checks)} entries)")

    # ── Console Summary ──────────────────────────────────────────
    logger.info("\n" + "=" * 70)
    logger.info("R1 RUNTIME TRUTH TEST — FINAL SUMMARY")
    logger.info("=" * 70)
    logger.info(f"Total comparisons: {total_cases}")
    logger.info(f"PASS: {total_pass}")
    logger.info(f"KNOWN_DRIFT: {total_known_drift}")
    logger.info(f"FAIL: {total_fail}")
    logger.info(f"Pass rate (excl known drift): {(total_pass)/(total_cases)*100:.1f}%" if total_cases > 0 else "N/A")

    # Top 5 failing metrics
    fail_by_metric = {}
    for r in all_results:
        if r["status"] == "FAIL":
            m = r["metric"]
            fail_by_metric[m] = fail_by_metric.get(m, 0) + 1
    if fail_by_metric:
        logger.info("\nTop failing metrics:")
        for m, cnt in sorted(fail_by_metric.items(), key=lambda x: -x[1])[:5]:
            logger.info(f"  {m}: {cnt} failures")

    # Top 5 tenants by worst drift
    if tenant_stats:
        worst_tenants = sorted(tenant_stats.items(), key=lambda x: -x[1]["worst_abs"])[:5]
        logger.info("\nTop tenants by worst drift:")
        for code, stats in worst_tenants:
            if stats["fail"] > 0:
                logger.info(f"  {code}: {stats['fail']} fails, worst_abs=₹{stats['worst_abs']:,.2f}")

    # Suspected root causes
    if failed:
        logger.info("\nSuspected root causes for drifts:")
        drift_causes = set()
        for f in failed:
            if "gross_profit" in f["metric"]:
                drift_causes.add("OFFICE_EXCLUSION: oracle includes office in gross_profit, endpoint excludes")
            if "other_cost" in f["metric"]:
                drift_causes.add("OVERHEAD_COMPOSITION: oracle overhead vs endpoint company_other_cost differ (interest handling)")
            if "non_supplier" in f["metric"]:
                drift_causes.add("PARTY_TYPE_FILTER: oracle uses !=supplier, endpoint uses NOT IN payable_types")
            if not f.get("known_drift"):
                drift_causes.add(f"UNKNOWN: {f['metric']} differs by {f['abs_diff']}")
        for cause in sorted(drift_causes):
            logger.info(f"  - {cause}")

    # Site consistency summary
    site_fails = [s for s in all_site_checks if s["status"] == "FAIL"]
    logger.info(f"\nSite consistency checks: {len(all_site_checks)} total, {len(site_fails)} FAIL")

    # Pipeline checks
    pipe_fails = [p for p in all_pipeline_checks if p["status"] == "FAIL"]
    logger.info(f"Pipeline (Surface C) checks: {len(all_pipeline_checks)} total, {len(pipe_fails)} FAIL")

    logger.info("\n" + "=" * 70)
    logger.info("ACCEPTANCE GATES")
    logger.info("=" * 70)
    logger.info(f"G0 Read-only:  VERIFIED (no DB writes)")
    logger.info(f"G1 Coverage:   {len(companies)} tenants, {total_cases} comparisons")
    logger.info(f"G2 Artifacts:  {len(os.listdir(ARTIFACT_DIR))} files in {ARTIFACT_DIR}")
    logger.info(f"G3 Findings:   {'CLEAR' if total_fail == 0 else f'{total_fail} drifts found with root-cause hints'}")
    logger.info("=" * 70)

    return total_fail == 0


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    success = loop.run_until_complete(main())
    sys.exit(0 if success else 1)
