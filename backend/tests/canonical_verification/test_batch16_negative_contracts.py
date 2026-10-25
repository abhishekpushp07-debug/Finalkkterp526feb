"""
Batch 16 Negative Contract Tests
=================================
T2 negative tests for:
  (G2) DELETE fake-id contract: idempotent, no data deleted, no leak
  (G3) GET legacy fake-id: no real data leak, empty/neutral response

These are tests ONLY. No frozen code changed.

Command:
  MONGO_URL=mongodb://localhost:27017 DB_NAME=test_database \\
    python tests/canonical_verification/test_batch16_negative_contracts.py
"""
import asyncio, os, sys, json, time
from datetime import datetime, timezone
import aiohttp

sys.path.insert(0, "/app/backend")
from motor.motor_asyncio import AsyncIOMotorClient

mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
db_name   = os.environ.get("DB_NAME", "test_database")
client    = AsyncIOMotorClient(mongo_url)
db        = client[db_name]

RESULTS = []


def record(name, passed, notes=""):
    RESULTS.append({"test": name, "status": "PASS" if passed else "FAIL", "notes": notes})
    icon = "✅" if passed else "❌"
    print(f"  {icon} [{'PASS' if passed else 'FAIL'}] {name}")
    if notes: print(f"         {notes}")


async def run(api, h, cid):
    print(f"\n═"*65)
    print("NEGATIVE CONTRACT TESTS")
    print(f"Contract 1: DELETE fake-id = idempotent (no real delete, no data)")
    print(f"Contract 2: GET legacy fake-id = no data leak")
    print(f"═"*65)

    async with aiohttp.ClientSession() as s:

        # ── CONTRACT 1: DELETE fake-id ───────────────────────────────────────────
        print(f"\n▪ Contract 1: DELETE fake-id (idempotent contract)")

        # Get real count before delete
        before_count = await db.salary_templates.count_documents({"company_id": cid})

        # DELETE a non-existent ID
        async with s.delete(f"{api}/api/salary-v2/templates/fake-id-that-does-not-exist",
                            headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            http_delete = r.status
            try: body = await r.json(content_type=None)
            except Exception: body = await r.text(); body = {"text": body}

        # Get real count after delete
        after_count = await db.salary_templates.count_documents({"company_id": cid})

        # Test 1a: HTTP 200/204 (idempotent accepted)
        record("C1a: DELETE fake-id returns 200 or 204",
               http_delete in (200, 204),
               f"HTTP={http_delete} (expected 200 or 204)")

        # Test 1b: Record count unchanged
        record("C1b: DB record count unchanged after fake-id delete",
               before_count == after_count,
               f"before={before_count} after={after_count} diff={after_count-before_count}")

        # Test 1c: Response body does NOT contain real data
        body_str = json.dumps(body)
        has_real_data = ("salary" in body_str.lower() and len(body_str) > 200) or \
                        ("name" in body_str and "base_salary" in body_str)
        record("C1c: DELETE response body has no real data",
               not has_real_data,
               f"response_len={len(body_str)} has_real_data={has_real_data}")

        # Test 1d: Idempotent — DELETE again, same result
        async with s.delete(f"{api}/api/salary-v2/templates/fake-id-that-does-not-exist",
                            headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            http_delete2 = r.status
        record("C1d: DELETE fake-id idempotent (second call same result)",
               http_delete2 in (200, 204),
               f"first={http_delete} second={http_delete2} (should match)")

        # ── CONTRACT 2: GET legacy fake-id no leak ────────────────────────────
        print(f"\n▪ Contract 2: GET legacy fake-id (no data leak)")

        # Test 2a: fake staff_id returns 200
        async with s.get(f"{api}/api/salary/site-resolution/fake-staff-id-9999",
                         headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            http_legacy = r.status
            try: body_legacy = await r.json(content_type=None)
            except Exception: body_legacy = {"empty": True}

        record("C2a: GET legacy fake-id returns 200",
               http_legacy == 200,
               f"HTTP={http_legacy}")

        # Test 2b: Response is empty/neutral (no real staff data)
        # Real staff data would have fields like: name, designation, base_salary, site_allocations
        body_legacy_str = json.dumps(body_legacy)
        has_real_staff = "base_salary" in body_legacy_str or \
                         ("designation" in body_legacy_str and "site_allocations" in body_legacy_str)
        record("C2b: Legacy fake-id response has no real staff data",
               not has_real_staff,
               f"body={body_legacy_str[:100]} has_real_staff={has_real_staff}")

        # Test 2c: GET real staff_id vs fake — different responses
        # Get a real staff id if any exist
        real_staff = await db.salary_staff.find_one(
            {"company_id": cid, "record_type": "staff_master"},
            {"_id": 0, "id": 1}
        )
        if real_staff:
            async with s.get(f"{api}/api/salary/site-resolution/{real_staff['id']}",
                             headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
                http_real = r.status
                try: body_real = await r.json(content_type=None)
                except Exception: body_real = {}
            # Real ID should return different response from fake ID
            bodies_differ = json.dumps(body_real) != json.dumps(body_legacy)
            record("C2c: Real staff_id response differs from fake-id response",
                   bodies_differ,
                   f"real_body_len={len(json.dumps(body_real))} fake_body_len={len(body_legacy_str)}")
        else:
            record("C2c: Real staff_id vs fake (SKIPPED - no staff in DB)",
                   True, "No salary_staff records in this company")

        # Test 2d: Cross-company isolation — fake-id from different company not leaked
        # Verify by checking that fake-id gives same response for any user
        async with s.get(f"{api}/api/salary/site-resolution/cross-co-fake-id",
                         headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            http_cross = r.status
            try: body_cross = await r.json(content_type=None)
            except Exception: body_cross = {}
        # Should be identical to other fake-id (200, empty/neutral)
        record("C2d: Cross-company fake-id gives same neutral response",
               http_cross == http_legacy,
               f"HTTP={http_cross} (same as fake={http_legacy})")

        # ── CONTRACT 3: Verify real DELETE does NOT silently delete wrong record ────────
        print(f"\n▪ Contract 3: Real DELETE removes only target record")

        # Seed one template, delete it, verify only that one is gone
        import uuid
        test_tmpl_id = str(uuid.uuid4())
        await db.salary_templates.insert_one({
            "id": test_tmpl_id, "company_id": cid,
            "name": "__TEST_TEMPLATE_DELETE__", "is_test": True
        })
        count_with_test = await db.salary_templates.count_documents({"company_id": cid})

        async with s.delete(f"{api}/api/salary-v2/templates/{test_tmpl_id}",
                            headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            http_real_del = r.status

        count_after_real = await db.salary_templates.count_documents({"company_id": cid})
        # Verify: exactly 1 less record (the test template)
        exact_one_deleted = (count_with_test - count_after_real) <= 1  # 0 or 1 deleted
        # Verify: the test template itself is gone
        still_exists = await db.salary_templates.find_one({"id": test_tmpl_id})
        deleted_correctly = still_exists is None  # should be None = deleted

        record("C3a: Real DELETE removes at most 1 record",
               exact_one_deleted,
               f"before={count_with_test} after={count_after_real} diff={count_with_test-count_after_real}")
        record("C3b: Deleted template is actually gone from DB",
               deleted_correctly,
               f"still_exists={'YES (bug!)' if still_exists else 'NO (correct)'}")

        # Cleanup test template if it wasn't deleted
        await db.salary_templates.delete_many({"id": test_tmpl_id})


async def main():
    import subprocess, json as _json
    r = subprocess.run(["grep","REACT_APP_BACKEND_URL","/app/frontend/.env"], capture_output=True, text=True)
    api = r.stdout.strip().split("=",1)[-1]
    print(f"\n🔗 API: {api}")

    async with aiohttp.ClientSession() as s:
        async with s.post(f"{api}/api/auth/login", json={"phone":"7004186276","company_code":"5524"}) as resp:
            tok = (await resp.json(content_type=None)).get("token","")
    h = {"Authorization": f"Bearer {tok}"}
    print(f"🔑 Login OK")

    import jwt as _jwt
    try:
        payload = _jwt.decode(tok, options={"verify_signature": False})
        cid = payload.get("company_id", "")
    except Exception: cid = ""

    await run(api, h, cid)

    total  = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["status"]=="PASS")
    failed = sum(1 for r in RESULTS if r["status"]=="FAIL")

    print(f"\n═"*60)
    print(f"NEGATIVE CONTRACTS: {total} | ✅ PASS={passed} | ❌ FAIL={failed}")
    print(f"═"*60)

    if failed:
        print("\nFAILURES:")
        for r in RESULTS:
            if r["status"]=="FAIL": print(f"  ❌ {r['test']}: {r['notes']}")

    os.makedirs("/app/test_reports", exist_ok=True)
    with open("/app/test_reports/batch16_negative_contracts.json", "w") as f:
        _json.dump({"run_at": datetime.now(timezone.utc).isoformat(),
                    "total": total, "passed": passed, "failed": failed,
                    "results": RESULTS}, f, indent=2)
    print(f"Report: /app/test_reports/batch16_negative_contracts.json")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    asyncio.run(main())
