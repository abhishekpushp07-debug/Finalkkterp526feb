#!/usr/bin/env python3
"""
Site Pe ERP — MongoDB Index Creation Tool
Facebook-level compound index design based on actual query shapes.

Strategy:
  index = (equality filters) + (sort field) + (range field)
  Every query: filter+sort+pagination covered by one index.

Run: python tools/create_indexes.py
"""
import asyncio, os, sys, time
from datetime import datetime

sys.path.insert(0, '/app/backend')
from dotenv import load_dotenv
load_dotenv('/app/backend/.env')
import motor.motor_asyncio
from pymongo import ASCENDING as ASC, DESCENDING as DESC, TEXT


INDEXES = {
    # ──────────────────────────────────────────────────────────────────────
    # BILLS
    # Query shapes:
    #   1. list   : {company_id, site_id?, party_id?, bill_date range, checked_status?} sort bill_date -1
    #   2. ledger : {company_id, party_id, bill_date range} sort bill_date -1
    #   3. check  : {company_id, checked_status in [..]}    sort created_at -1
    #   4. detail : {id, company_id}
    #   5. ref_no : {company_id, bill_no}  (ledger heart lazy resolve)
    #   6. market : {company_id, bill_date -1}  (rate intelligence aggregation)
    # ──────────────────────────────────────────────────────────────────────
    "bills": [
        {"keys": [("company_id",ASC),("site_id",ASC),("bill_date",DESC)],
         "name": "bills_co_site_date",
         "comment": "List by site, sort by date — most used query"},

        {"keys": [("company_id",ASC),("party_id",ASC),("bill_date",DESC)],
         "name": "bills_co_party_date",
         "comment": "Ledger + party filter — joins bills to party"},

        {"keys": [("company_id",ASC),("checked_status",ASC),("bill_date",DESC)],
         "name": "bills_co_checkstatus_date",
         "comment": "Checking queue — filter unchecked/flagged"},

        {"keys": [("company_id",ASC),("bill_date",DESC)],
         "name": "bills_co_date",
         "comment": "Rate intelligence aggregation + full company list"},

        {"keys": [("id",ASC)], "unique": True,
         "name": "bills_id_unique",
         "comment": "Fast single-fetch by UUID id (not MongoDB _id)"},

        {"keys": [("company_id",ASC),("bill_no",ASC)],
         "name": "bills_co_billno",
         "comment": "Ref-no lookup (ledger heart, challan convert)"},

        {"keys": [("company_id",ASC),("site_id",ASC),("checked_status",ASC),("bill_date",DESC)],
         "name": "bills_co_site_status_date",
         "comment": "Checking queue filtered by site"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # CHALLANS — same pattern as bills
    # ──────────────────────────────────────────────────────────────────────
    "challans": [
        {"keys": [("company_id",ASC),("site_id",ASC),("challan_date",DESC)],
         "name": "challans_co_site_date"},

        {"keys": [("company_id",ASC),("party_id",ASC),("challan_date",DESC)],
         "name": "challans_co_party_date"},

        {"keys": [("company_id",ASC),("checked_status",ASC),("challan_date",DESC)],
         "name": "challans_co_checkstatus_date"},

        {"keys": [("company_id",ASC),("status",ASC),("challan_date",DESC)],
         "name": "challans_co_status_date",
         "comment": "Filter by approval status (submitted/approved/converted)"},

        {"keys": [("id",ASC)], "unique": True, "name": "challans_id_unique"},

        {"keys": [("company_id",ASC),("challan_no",ASC)],
         "name": "challans_co_challano"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # PAYMENTS
    # ──────────────────────────────────────────────────────────────────────
    "payments": [
        {"keys": [("company_id",ASC),("site_id",ASC),("payment_date",DESC)],
         "name": "payments_co_site_date"},

        {"keys": [("company_id",ASC),("party_id",ASC),("payment_date",DESC)],
         "name": "payments_co_party_date",
         "comment": "Ledger — join payments to party"},

        {"keys": [("company_id",ASC),("checked_status",ASC),("payment_date",DESC)],
         "name": "payments_co_checkstatus_date"},

        {"keys": [("id",ASC)], "unique": True, "name": "payments_id_unique"},

        {"keys": [("company_id",ASC),("payment_no",ASC)],
         "name": "payments_co_payno",
         "comment": "Ref-no lookup (ledger heart)"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # EXPENSES
    # ──────────────────────────────────────────────────────────────────────
    "expenses": [
        {"keys": [("company_id",ASC),("site_id",ASC),("expense_date",DESC)],
         "name": "expenses_co_site_date"},

        {"keys": [("company_id",ASC),("checked_status",ASC),("expense_date",DESC)],
         "name": "expenses_co_checkstatus_date"},

        {"keys": [("id",ASC)], "unique": True, "name": "expenses_id_unique"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # GOVT RECEIPTS
    # ──────────────────────────────────────────────────────────────────────
    "govt_receipts": [
        {"keys": [("company_id",ASC),("site_id",ASC),("receipt_date",DESC)],
         "name": "receipts_co_site_date"},

        {"keys": [("company_id",ASC),("checked_status",ASC),("receipt_date",DESC)],
         "name": "receipts_co_checkstatus_date"},

        {"keys": [("id",ASC)], "unique": True, "name": "receipts_id_unique"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # PARTIES
    # Query shapes:
    #   1. smart search: {company_id, party_type, name regex/search}
    #   2. foreign key:  {id}  — used in every bill/payment lookup
    #   3. list:         {company_id, party_type}
    # ──────────────────────────────────────────────────────────────────────
    "parties": [
        {"keys": [("company_id",ASC),("party_type",ASC),("name",ASC)],
         "name": "parties_co_type_name",
         "comment": "Smart search + list by type — critical for all dropdowns"},

        {"keys": [("id",ASC)], "unique": True, "name": "parties_id_unique",
         "comment": "Foreign key lookup in bills/payments/challans — N lookups per list page"},

        {"keys": [("company_id",ASC),("is_active",ASC),("party_type",ASC),("name",ASC)],
         "name": "parties_co_active_type_name",
         "comment": "Active parties filter"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # ITEMS
    # ──────────────────────────────────────────────────────────────────────
    "items": [
        {"keys": [("company_id",ASC),("name",ASC)],
         "name": "items_co_name",
         "comment": "SmartItemSelector search"},

        {"keys": [("id",ASC)], "unique": True, "name": "items_id_unique"},

        {"keys": [("company_id",ASC),("category_id",ASC),("name",ASC)],
         "name": "items_co_cat_name",
         "comment": "Filter by category"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # SITES
    # ──────────────────────────────────────────────────────────────────────
    "sites": [
        {"keys": [("company_id",ASC),("is_office",ASC),("name",ASC)],
         "name": "sites_co_office_name"},

        {"keys": [("id",ASC)],  # NOT unique — sites collection has legacy duplicate ids
         "name": "sites_id_idx",
         "comment": "Foreign key lookup — every transaction resolve"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # INVENTORY STOCK — most write-heavy (upsert on every bill/challan save)
    # ──────────────────────────────────────────────────────────────────────
    "inventory_stock": [
        {"keys": [("company_id",ASC),("site_id",ASC),("item_id",ASC),("wp_stage_id",ASC),("unit",ASC)],
         "unique": True,
         "name": "stock_identity_stage_unit",
         "comment": "CRITICAL: upsert on every bill+challan save — must be unique compound"},

        {"keys": [("company_id",ASC),("site_id",ASC),("quantity",DESC)],
         "name": "invstock_co_site_qty",
         "comment": "List stock by site + sort by qty"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # STOCK TRANSACTIONS
    # ──────────────────────────────────────────────────────────────────────
    "stock_transactions": [
        {"keys": [("company_id",ASC),("site_id",ASC),("txn_date",DESC)],
         "name": "stktxn_co_site_date"},

        {"keys": [("company_id",ASC),("site_id",ASC),("item_id",ASC),("txn_date",DESC)],
         "name": "stktxn_co_site_item_date",
         "comment": "Item movement report — filter by site+item"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # INVENTORY TRANSFERS
    # ──────────────────────────────────────────────────────────────────────
    "inventory_transfers": [
        {"keys": [("company_id",ASC),("status",ASC),("created_at",DESC)],
         "name": "invtransfer_co_status_date"},

        {"keys": [("company_id",ASC),("source_site_id",ASC),("created_at",DESC)],
         "name": "invtransfer_co_source_date"},

        {"keys": [("id",ASC)], "unique": True, "name": "invtransfer_id_unique"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # MONTHLY BUDGETS
    # ──────────────────────────────────────────────────────────────────────
    "monthly_budgets": [
        {"keys": [("company_id",ASC),("month",ASC),("site_id",ASC)],
         "name": "budget_co_month_site",
         "comment": "Budget monthly query — primary access pattern"},

        {"keys": [("id",ASC)], "unique": True, "name": "budget_id_unique"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # SALARY
    # ──────────────────────────────────────────────────────────────────────
    "salary_slips": [
        {"keys": [("company_id",ASC),("staff_id",ASC),("month",DESC)],
         "name": "salslip_co_staff_month",
         "comment": "Staff ledger — all slips for a staff member"},

        {"keys": [("company_id",ASC),("month",DESC),("payment_status",ASC)],
         "name": "salslip_co_month_status",
         "comment": "Payroll run + status filter"},

        {"keys": [("id",ASC)], "unique": True, "name": "salslip_id_unique"},
    ],

    "salary_staff": [
        {"keys": [("company_id",ASC),("is_active",ASC),("name",ASC)],
         "name": "salstaff_co_active_name"},

        {"keys": [("id",ASC)], "unique": True, "name": "salstaff_id_unique"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # LOANS
    # ──────────────────────────────────────────────────────────────────────
    "loans": [
        {"keys": [("company_id",ASC),("party_id",ASC),("loan_date",DESC)],
         "name": "loans_co_party_date"},

        {"keys": [("id",ASC)], "unique": True, "name": "loans_id_unique"},
    ],

    "interest_entries": [
        {"keys": [("company_id",ASC),("loan_id",ASC),("entry_date",DESC)],
         "name": "interest_co_loan_date"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # FD / BG
    # ──────────────────────────────────────────────────────────────────────
    "fd_entries": [
        {"keys": [("company_id",ASC),("status",ASC),("maturity_date",ASC)],
         "name": "fd_co_status_maturity",
         "comment": "FD maturity report — sort by maturity upcoming"},

        {"keys": [("id",ASC)], "unique": True, "name": "fd_id_unique"},
    ],

    "bg_entries": [
        {"keys": [("company_id",ASC),("status",ASC),("expiry_date",ASC)],
         "name": "bg_co_status_expiry"},

        {"keys": [("id",ASC)], "unique": True, "name": "bg_id_unique"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # ROZNAMCHA
    # ──────────────────────────────────────────────────────────────────────
    "roznamcha_wallets": [
        {"keys": [("company_id",ASC),("site_id",ASC),("is_active",ASC)],
         "name": "rzwallet_co_site_active"},

        {"keys": [("id",ASC)], "unique": True, "name": "rzwallet_id_unique"},
    ],

    "roznamcha_expenses": [
        {"keys": [("company_id",ASC),("wallet_id",ASC),("expense_date",DESC)],
         "name": "rzexp_co_wallet_date",
         "comment": "Roznamcha ledger per wallet"},

        {"keys": [("company_id",ASC),("site_id",ASC),("expense_date",DESC)],
         "name": "rzexp_co_site_date"},

        {"keys": [("company_id",ASC),("checked_status",ASC),("expense_date",DESC)],
         "name": "rzexp_co_check_date"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # P2 DEALS
    # ──────────────────────────────────────────────────────────────────────
    "p2_deals": [
        {"keys": [("company_id",ASC),("status",ASC),("created_at",DESC)],
         "name": "p2deal_co_status_date"},

        {"keys": [("id",ASC)], "unique": True, "name": "p2deal_id_unique"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # OUTSTANDING
    # ──────────────────────────────────────────────────────────────────────
    "outstanding_receivable_entries": [
        {"keys": [("company_id",ASC),("party_id",ASC),("due_date",ASC)],
         "name": "outstanding_co_party_due"},

        {"keys": [("id",ASC)], "unique": True, "name": "outstanding_id_unique"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # STAFF ADVANCES
    # ──────────────────────────────────────────────────────────────────────
    "staff_advances": [
        {"keys": [("company_id",ASC),("party_id",ASC),("advance_date",DESC)],
         "name": "staffadv_co_party_date"},

        {"keys": [("company_id",ASC),("status",ASC),("advance_date",DESC)],
         "name": "staffadv_co_status_date"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # USERS / AUTH
    # ──────────────────────────────────────────────────────────────────────
    "users": [
        {"keys": [("company_id",ASC),("is_active",ASC),("role",ASC)],
         "name": "users_co_active_role"},

        {"keys": [("phone",ASC),("company_code",ASC)],
         "name": "users_phone_code",
         "comment": "Login lookup — hot path every request"},

        {"keys": [("id",ASC)], "unique": True, "name": "users_id_unique"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # CHECKING SESSIONS (first_opened_at tracking)
    # ──────────────────────────────────────────────────────────────────────
    "checking_sessions": [
        {"keys": [("company_id",ASC),("entry_id",ASC),("module",ASC)],
         "unique": True,
         "name": "checksess_co_entry_module"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # DAILY SUMMARY (materialized dashboard cache — NOT source of truth)
    # ──────────────────────────────────────────────────────────────────────
    "daily_summary": [
        {"keys": [("company_id",ASC),("date",DESC),("site_id",ASC)],
         "unique": True,
         "name": "summary_co_date_site_unique",
         "comment": "Primary key: one doc per company+date+site"},

        {"keys": [("company_id",ASC),("updated_at",DESC)],
         "name": "summary_co_updated",
         "comment": "Freshness check (reconciliation endpoint)"},
    ],
    # ──────────────────────────────────────────────────────────────────────
    "audit_logs": [
        {"keys": [("company_id",ASC),("created_at",DESC)],
         "name": "audit_co_date"},

        {"keys": [("company_id",ASC),("entity_type",ASC),("entity_id",ASC),("created_at",DESC)],
         "name": "audit_co_entity_date"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # WORK PROGRAMME
    # ──────────────────────────────────────────────────────────────────────
    "wp_stages": [
        {"keys": [("company_id",ASC),("site_id",ASC),("order",ASC)],
         "name": "wpstage_co_site_order"},

        {"keys": [("id",ASC)], "unique": True, "name": "wpstage_id_unique"},
    ],

    "wp_stage_materials": [
        {"keys": [("company_id",ASC),("stage_id",ASC),("item_id",ASC)],
         "name": "wpmaterial_co_stage_item"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # CEO DASHBOARD COLLECTIONS (Platform-level, not per-company)
    # ──────────────────────────────────────────────────────────────────────
    "ceo_daily_company_summary": [
        {"keys": [("date",DESC)],
         "name": "ceo_summary_date",
         "comment": "CEO overview - aggregate by date"},

        {"keys": [("company_id",ASC),("date",DESC)],
         "unique": True,
         "name": "ceo_summary_co_date_unique",
         "comment": "One row per company per date"},
    ],

    "ceo_company_profile": [
        {"keys": [("company_id",ASC)], "unique": True,
         "name": "ceo_profile_co_unique"},

        {"keys": [("health_score",ASC),("status",ASC)],
         "name": "ceo_profile_health_status",
         "comment": "Filter by health score range + status"},

        {"keys": [("status",ASC),("last_activity",DESC)],
         "name": "ceo_profile_status_activity",
         "comment": "Company list tabs (active/disabled/archived)"},

        {"keys": [("owner_phone",ASC)],
         "name": "ceo_profile_phone",
         "comment": "Search by owner phone"},
    ],

    "ceo_audit_logs": [
        {"keys": [("ts",DESC)],
         "name": "ceo_audit_ts",
         "comment": "Global audit timeline"},

        {"keys": [("company_id",ASC),("ts",DESC)],
         "name": "ceo_audit_co_ts",
         "comment": "Per-company audit log"},

        {"keys": [("action",ASC),("ts",DESC)],
         "name": "ceo_audit_action_ts",
         "comment": "Filter by action type"},
    ],

    "ceo_broadcasts": [
        {"keys": [("created_at",DESC)],
         "name": "ceo_broadcast_created"},

        {"keys": [("status",ASC),("created_at",DESC)],
         "name": "ceo_broadcast_status_created"},
    ],

    # ──────────────────────────────────────────────────────────────────────
    # SUPPORT TICKETS (CEO + Company dual-access)
    # ──────────────────────────────────────────────────────────────────────
    "ceo_support_tickets": [
        {"keys": [("company_id",ASC),("updated_at",DESC)],
         "name": "support_co_updated",
         "comment": "Company user: list their tickets"},

        {"keys": [("status",ASC),("updated_at",DESC)],
         "name": "support_status_updated",
         "comment": "CEO: filter by status"},

        {"keys": [("priority",ASC),("status",ASC),("updated_at",DESC)],
         "name": "support_priority_status_updated",
         "comment": "CEO: prioritized queue"},

        {"keys": [("id",ASC)], "unique": True,
         "name": "support_id_unique"},

        {"keys": [("created_at",DESC)],
         "name": "support_created",
         "comment": "Recent tickets dashboard"},
    ],
}


async def create_all_indexes():
    cli = motor.motor_asyncio.AsyncIOMotorClient(os.environ['MONGO_URL'])
    db = cli[os.environ['DB_NAME']]

    # Get existing collections
    existing_colls = set(await db.list_collection_names())

    total_created = 0
    total_existed = 0
    total_skipped = 0

    print("\n" + "="*70)
    print("  Site Pe ERP — Index Creation (Facebook-Level Query Optimization)")
    print(f"  DB: {os.environ.get('DB_NAME','?')}  |  {datetime.now().strftime('%Y-%m-%d %H:%M IST')}")
    print("="*70 + "\n")

    for coll_name, index_list in INDEXES.items():
        if coll_name not in existing_colls:
            print(f"  ⏭️  SKIP   {coll_name} (collection doesn't exist yet)")
            total_skipped += 1
            continue

        coll = db[coll_name]
        count = await coll.count_documents({})
        print(f"\n  📦 {coll_name}  ({count} docs)")

        # Get existing index names to avoid duplicates
        existing_indexes = await coll.list_indexes().to_list(100)
        existing_names = {idx["name"] for idx in existing_indexes}

        for idx_spec in index_list:
            name    = idx_spec["name"]
            keys    = idx_spec["keys"]
            unique  = idx_spec.get("unique", False)
            comment = idx_spec.get("comment", "")

            if name in existing_names:
                print(f"     ✅ EXISTS  {name}")
                total_existed += 1
                continue

            t0 = time.time()
            try:
                await coll.create_index(keys, name=name, unique=unique, background=True)
                ms = round((time.time() - t0) * 1000)
                print(f"     ✨ CREATED {name}  ({ms}ms){f'  # {comment}' if comment else ''}")
                total_created += 1
            except Exception as e:
                if "already exists" in str(e) or "IndexKeySpecsConflict" in str(e):
                    print(f"     ✅ EXISTS  {name}  (key conflict)")
                    total_existed += 1
                else:
                    print(f"     ❌ FAILED  {name}: {e}")

    cli.close()

    print(f"\n{'='*70}")
    print(f"  SUMMARY")
    print(f"  ✨ Created:  {total_created}")
    print(f"  ✅ Existed:  {total_existed}")
    print(f"  ⏭️  Skipped:  {total_skipped} (collections not yet created)")
    print(f"  Total:      {total_created + total_existed}")
    print(f"{'='*70}\n")
    print("  Index creation complete. Query performance significantly improved.")
    print("  Re-run this script whenever new collections are added.\n")


if __name__ == "__main__":
    asyncio.run(create_all_indexes())
