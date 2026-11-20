"""Read-only. Runs the same list/report builders from a backend folder and writes their payloads.
python before_after.py <backend_dir> <out.json> <company_code> <owner_phone>
Run once on the code before Step 1 (git archive HEAD) and once on today's code; compare with compare.py."""
import asyncio
import json
import os
import sys

backend, out, code, phone = sys.argv[1:5]
sys.path.insert(0, backend)
os.chdir(backend)
from dotenv import load_dotenv  # noqa: E402

load_dotenv('/app/backend/.env')


async def main():
    from deps import raw_db
    from access_control.service import load_access, fetch_user_access
    company = await raw_db.companies.find_one({'code': code})
    row = await raw_db.users.find_one({'company_id': company['id'], 'phone': phone})
    user, rows = await fetch_user_access(raw_db, company['id'], row['id'])
    user.update(await load_access(raw_db, user, rows))
    import register_reports as rr
    from routers import transactions as tx, inventory as inv
    from checking_reports import supplier_unchecked
    from approval_reports import approval_workflow
    jobs = {
        'legacy_bills': lambda: rr.legacy_register('bills', user, None, None, None, None),
        'legacy_challans': lambda: rr.legacy_register('challans', user, None, None, None),
        'legacy_payments': lambda: rr.legacy_register('payments', user, None, None, None, None),
        'challan_register': lambda: rr.challan_register(user, None, None, None),
        'mismatch': lambda: rr.mismatch_report(user, None, None, None),
        'grn_register': lambda: rr.grn_register(user, None, None, None),
        'detailed_bills': lambda: rr.detailed_register('bills', user, None, None, None, 1, 200),
        'detailed_challans': lambda: rr.detailed_register('challans', user, None, None, None, 1, 200),
        'supplier_unchecked': lambda: supplier_unchecked(user, None, None, None, []),
        'approval_workflow': lambda: approval_workflow(user),
        'bills_list': lambda: tx.get_bills(user=user, limit=500),
        'challans_list': lambda: tx.get_challans(user=user, limit=500),
        'checking_pending': lambda: tx.get_pending_entries(user=user),
        'stock': lambda: inv.get_inventory_stock(user=user),
    }
    result = {}
    for name, job in jobs.items():
        try:
            result[name] = await job()
        except Exception as e:  # noqa: BLE001
            result[name] = {'ERROR': f'{type(e).__name__}: {e}'}
    with open(out, 'w') as f:
        json.dump(result, f, default=str, sort_keys=True)
    print(out, {k: ('ERROR ' + v['ERROR'][:120]) if isinstance(v, dict) and 'ERROR' in v else 'ok' for k, v in result.items()})


asyncio.run(main())
