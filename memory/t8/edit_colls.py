import os, sys, inspect, re
sys.path.insert(0, "/app/backend"); os.chdir("/app/backend")
from dotenv import load_dotenv; load_dotenv(".env")
import server
from fastapi.routing import APIRoute
WANT = {"/api/bills/{bill_id}", "/api/challans/{challan_id}", "/api/expenses/{expense_id}", "/api/fee-register/entries/{bill_id}", "/api/govt-demand/entries/{bill_id}",
        "/api/govt-receipts/{receipt_id}", "/api/inventory/transactions/{transaction_id}", "/api/kiraya-register/entries/{entry_id}", "/api/labour-register/entries/{entry_id}",
        "/api/labour-register/subcontract-bills/{bill_id}", "/api/loans-v2/{loan_id}/payments/{payment_id}", "/api/other-income/entries/{entry_id}", "/api/p2/deals/{deal_id}",
        "/api/p2/receipts/{receipt_id}", "/api/payments/{payment_id}", "/api/pc/entries/{entry_id}", "/api/roznamcha/adjustment/{entry_id}", "/api/roznamcha/expenses/{expense_id}",
        "/api/roznamcha/transfer/{transfer_id}", "/api/salary-tds/deposits/{deposit_id}", "/api/salary-v2/payments/{payment_id}", "/api/site-transfers/{transfer_id}",
        "/api/stock-count/sessions/{session_id}", "/api/supplier-settlements/bills/{bill_id}/withholding-remittances/{remittance_id}", "/api/trip-register/entries/{entry_id}"}
for r in server.app.routes:
    if isinstance(r, APIRoute) and r.path in WANT and "PUT" in r.methods:
        fn = r.endpoint
        while hasattr(fn, "__wrapped__"):
            fn = fn.__wrapped__
        try:
            src = inspect.getsource(fn)
        except Exception as e:
            src = str(e)
        colls = sorted(set(re.findall(r"db\.(\w+)\.(?:find_one|update_one|find_one_and_update)", src)))
        calls = re.findall(r"await (\w+(?:\.\w+)?)\(", src)[:4]
        print(r.path, "|", fn.__module__, fn.__name__, "|", colls, "|", calls)
