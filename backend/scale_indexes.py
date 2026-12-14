"""COMPANY_INDEXES_V1 (scale plan F1): company-first indexes so a company reads only its own rows; same answers; built once at server start."""
import logging

from deps import raw_db

logger = logging.getLogger("perf")

COMPANY_FIRST = (
    "opening_balances", "verification_audit", "p2_receipts", "site_works", "fd_master", "permissions", "p2_expenses", "bg_master", "client_portal_sessions",
    "stock_counts", "universal_book_parts", "bg_charges", "bg_expenses", "cron_runs", "client_portal_keys", "designations", "client_companies",
    "employee_daily_reports", "special_expenses", "backup_records", "bg_purposes", "wp_stage_material_plan", "backup_runs", "client_portal_packs",
    "fd_bg_deleted", "wp_stage_material_exec", "wp_stage_achieved_monthly", "statement_runs", "wp_stage_plan_monthly", "checking_settings",
    "lender_statements", "client_portal_books", "salary_entries", "dues_book_file_parts", "company_logos", "wp_site_config", "budget_audit",
    "bg_lien_events", "labour_categories", "client_portal", "receivable_entries", "wallet_settings", "ca_tally_settings", "ca_tally_lists",
    "ca_tally_daybooks", "cost_centers", "equipment_assignments", "tax_office_years", "wallet_link_reports", "ca_tally_dup_ok", "client_portal_codes",
    "client_portal_meta", "universal_book_settings", "user_settings", "loans", "loan_interest_audit", "departments", "stock_transfers", "bg_entries",
    "fd_entries", "profit_settings", "salary_templates", "saved_filters", "site_transfers", "transfer_accounting", "upload_sessions", "wp_templates",
    "backup_logs", "export_jobs", "report_jobs_v1", "report_snapshots_daily_v1", "photo_archive_runs", "photo_delete_switch", "upload_chunks",
    "site_status_claims", "roznamcha_wallets", "fd_income", "bank_write_fences", "company_emergency", "security_code_guard", "shared_counters",
)


async def ensure_indexes():
    from feature_flags import flag_state
    if flag_state("COMPANY_INDEXES_V1") in ("DISABLED", "SHADOW"):
        return
    made = 0
    for name in COMPANY_FIRST:
        existing = await raw_db[name].index_information()
        if any(list(info["key"])[0][0] == "company_id" and "partialFilterExpression" not in info for info in existing.values()):
            continue   # a partial index (e.g. "one factory wallet") cannot serve a plain company read
        await raw_db[name].create_index([("company_id", 1)], name=f"ix_{name}_company")
        made += 1
    import checking_types   # R-BUG-472: Checking and Approval Workflow read every entry type of a company newest first
    for name in checking_types.TYPES:
        if not any(list(info["key"])[:2] == [("company_id", 1), ("created_at", -1)] for info in (await raw_db[name].index_information()).values()):
            await raw_db[name].create_index([("company_id", 1), ("created_at", -1)], name=f"ix_{name}_company_created")
            made += 1
    logger.info("INDEXES|company_first|%d made, %d checked", made, len(COMPANY_FIRST))
