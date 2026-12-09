"""
Feature Flags — Site Pe ERP
Every report/logic change is gated behind a flag.
States: DISABLED | SHADOW | CANARY | ENABLED

SHADOW  = run both old+new, log diff, return OLD (safe parallel testing)
CANARY  = enabled for testing only, return NEW
ENABLED = fully live, return NEW
DISABLED = rollback, return OLD
"""
import logging
import os

logger = logging.getLogger("feature_flags")

# ─────────────────────────────────────────────────────────────────────────────
# FLAG REGISTRY
# Add every new report/logic change here before touching code.
# Format: 'FLAG_NAME': ('STATE', 'description', 'date_added')
# ─────────────────────────────────────────────────────────────────────────────
FLAG_REGISTRY: dict = {
    "CHALLAN_SUPPLIER_ONLY_V27":              ("ENABLED",  "Owner 2026-12-07 (Phase 2.2): a new challan is only for a Supplier (maal); other types use their own forms; DISABLED = any party type", "2026-12-08"),
    "SITE_PROFIT_ONE_PASS_V1":                ("ENABLED",  "Speed: per-site profit reads every source once for all sites (same figures); DISABLED = old oracle-per-site path", "2026-11-23"),
    "KHARCHA_SUPPLIER_ADVANCE_INFO_V27":      ("ENABLED",  "Owner 2026-12-07: Advance to Supplier is only shown (sirf jaankari), never in Total Expense / Status / profit; DISABLED = 26 Nov rule", "2026-12-07"),
    "KHARCHA_OLD_PL_MILAAN_V27":              ("ENABLED",  "Owner 2026-12-07 (Kharcha Pocket 6 Milaan): Site-wise P&L and Site Performance take their kharcha from the Current Status card (one number); OFF = old oracle costs", "2026-12-07"),
    "KHARCHA_INTEREST_PAID_V27":              ("ENABLED",  "Owner 2026-12-07 (Kharcha Pocket 5): lender kharcha = interest actually paid (loan payment's interest part; reversal / lender refund minus) at the loan's site; principal never; a plain payment to a lender is never kharcha", "2026-12-07"),
    "KHARCHA_STAFF_PAID_V27":                 ("ENABLED",  "Owner 2026-12-07 (Kharcha Pocket 4): staff kharcha = salary paid + Salary TDS deposited + staff advance given (refund minus) + wallet to staff; salary earned is only the staff's baaki; DISABLED = earned salary + unadjusted advance", "2026-12-07"),
    "KHARCHA_ALL_INDIVIDUAL_PAYMENTS_V27":    ("ENABLED",  "Owner 2026-12-07 (Kharcha Pocket 3): every payment to a labour contractor / subcontractor / bank / govt / new type is kharcha (Payment + TDS in full); Supplier payment (sirf jaankari) = Supplier type only; DISABLED = 26 Nov exclusion", "2026-12-07"),
    "SPECIAL_EXPENSE_SEPARATE_V1":            ("ENABLED",  "Budget Special Expense shown as its own Insights cards / column; never added into Total Expense", "2026-11-20"),
    # ── Phase 1: Canonical Party Reports (Dec 2025) ─────────────────────────
    "PARTY_LENDER_INTEREST_CANONICAL_V2":     ("ENABLED",  "C5: loans_v2 + loan_schedule_v2 instead of orphaned collections", "2025-12-01"),
    "PARTY_STAFF_ADVANCE_SALARY_MODULE_V2":   ("ENABLED",  "C3: salary_payments collection instead of db.payments", "2025-12-01"),
    "PARTY_LABOUR_OPENING_BALANCE_V2":        ("ENABLED",  "C4: opening_balance added to due calculation", "2025-12-01"),
    "PARTY_LEDGER_DATE_FILTER_V2":            ("ENABLED",  "R38: date range now applied to bill/payment queries", "2025-12-01"),
    "BILLS_ANALYSIS_GRAND_TOTAL_V2":          ("ENABLED",  "R2: grand_total instead of total_amount, site_transfer_bill excluded", "2025-12-01"),
    "SUPPLIER_ANALYSIS_CANONICAL_V2":         ("ENABLED",  "R37: grand_total + opening_balance", "2025-12-01"),
    "SUBCONTRACTOR_ANALYSIS_CANONICAL_V2":    ("ENABLED",  "R39: grand_total + opening_balance", "2025-12-01"),
    "OUTSTANDING_SUMMARY_CANONICAL_V2":       ("ENABLED",  "R41: grand_total + site_transfer_bill excluded + opening_balance", "2025-12-01"),
    "CREDIT_ANALYSIS_CANONICAL_V2":           ("ENABLED",  "R43: grand_total + site_transfer_bill excluded + opening_balance", "2025-12-01"),
    "OUTSTANDING_PAYABLES_WITH_OB_V2":        ("ENABLED",  "R11: opening_balance from party records added", "2025-12-01"),
    # ── Phase 3-5: Project/Site/Expense fixes (Dec 2025) ─────────────────────
    "SITE_COST_SPLIT_EXCLUDE_SALARY_V2":      ("ENABLED",  "B2: expenses excludes salary; site_transfer_bill excluded from other", "2025-12-01"),
    "PROJECT_OVERVIEW_GRAND_TOTAL_V2":        ("ENABLED",  "R25: grand_total, site_transfer_bill excluded", "2025-12-01"),
    "PROJECT_COST_ANALYSIS_CANONICAL_V2":     ("ENABLED",  "R27: grand_total + site_transfer_bill excluded + salary excluded from DK", "2025-12-01"),
    "WEEKLY_SUMMARY_CANONICAL_V2":            ("ENABLED",  "R35: grand_total + site_transfer_bill excluded + salary excluded from DK", "2025-12-01"),
    "MONTHLY_REVIEW_CANONICAL_V2":            ("ENABLED",  "R36: grand_total + site_transfer_bill excluded + salary excluded from DK", "2025-12-01"),
    # ── Phase 9-15: Legacy + Site Transfer + P2 + Roznamcha (Dec 2025) ──────────
    "LEGACY_SITE_PROFIT_CANONICAL_V2":        ("ENABLED",  "Legacy site-profit: now uses profit_engine (grand_total, salary_payments, excl transfers)", "2025-12-01"),
    "LEGACY_DUES_SUMMARY_CANONICAL_V2":       ("ENABLED",  "Legacy dues-summary: grand_total + opening_balance + excl site_transfer_bill", "2025-12-01"),
    "LEGACY_PARTY_OUTSTANDING_CANONICAL_V2":  ("ENABLED",  "Legacy party-outstanding: grand_total + opening_balance + excl site_transfer_bill", "2025-12-01"),
    "LEGACY_BILL_REGISTER_TOTAL_V2":          ("ENABLED",  "Legacy bill-register: total uses grand_total", "2025-12-01"),
    "LEGACY_EXPORT_DUES_CANONICAL_V2":        ("ENABLED",  "Legacy Excel/PDF dues export: grand_total + excl site_transfer_bill", "2025-12-01"),
    # ── Ambiguous resolutions (Dec 2025) ─────────────────────────────────────
    "RESOURCE_UTILIZATION_BOTH_BASIS_V2":     ("ENABLED",  "R29: both cash(payments) AND accrual(bills.grand_total) shown", "2025-12-01"),
    "MATERIAL_VS_BUDGET_BILLS_CANONICAL_V2":  ("ENABLED",  "R30: bills.grand_total (canonical) instead of challans.total_amount", "2025-12-01"),

    # ── Batch 1 Fixes: A1 + B1 site_transfer_bill exclusion (default DISABLED = OFF) ──
    "A1_SUPPLIER_DUE_EXCLUDE_TRANSFERS_V2":  ("DISABLED", "A1: exclude site_transfer_bill from supplier due summary bills query", "2025-12-01"),
    "B1_SITE_SNAPSHOT_EXCLUDE_TRANSFERS_V2": ("DISABLED", "B1: exclude site_transfer_bill from site money snapshot billed amount", "2025-12-01"),
    # ── Batch 2+3 Fixes: C1, C4, D1, E4 site_transfer_bill exclusion (default DISABLED) ──
    "C1_PARTY_SUMMARY_EXCLUDE_TRANSFERS_V2":   ("DISABLED", "C1: exclude site_transfer_bill from party summary bills query", "2025-12-01"),
    "C4_LABOUR_EXCLUDE_TRANSFERS_V2":          ("DISABLED", "C4: exclude site_transfer_bill from labour/subcontract bills query", "2025-12-01"),
    "D1_COMPANY_SUMMARY_EXCLUDE_TRANSFERS_V2": ("DISABLED", "D1: exclude site_transfer_bill from company money summary billed/due", "2025-12-01"),
    "E4_DUE_VS_PAID_EXCLUDE_TRANSFERS_V2":     ("DISABLED", "E4: exclude site_transfer_bill from due-vs-paid bills query", "2025-12-01"),
    # ── Batch 4-6 Fixes: R78, R88, R90 grand_total (default DISABLED) ──────────
    "R78_TRANSACTION_SUMMARY_GRAND_TOTAL_V2":  ("ENABLED",  "R78: transaction_summary bill amounts use grand_total (already live)", "2025-12-01"),
    "R88_KPI_DASHBOARD_GRAND_TOTAL_V2":        ("ENABLED",  "R88: kpi_dashboard cost uses grand_total + salary excluded from DK (already live)", "2025-12-01"),
    "R90_OPS_SUMMARY_GRAND_TOTAL_V2":          ("ENABLED",  "R90: operations_summary total_billed uses grand_total + excl transfers (already live)", "2025-12-01"),
    "A5_UNCHECKED_EXCLUDE_TRANSFERS_V2":     ("DISABLED", "A5: exclude site_transfer_bill from unchecked list (no external dues from transfers)", "2025-12-01"),
    "B4_SITE_DUE_EXCLUDE_TRANSFERS_V2":      ("DISABLED", "B4: exclude site_transfer_bill from site due snapshot (destination records income auto)", "2025-12-01"),
    # ── Batch 7-9 Fixes: Legacy PDF export (default DISABLED) ───────────────────
    "LEGACY_PDF_BILL_REGISTER_GRAND_TOTAL_V2": ("DISABLED", "Legacy PDF bill-register export: per-bill and TOTAL use grand_total", "2025-12-01"),
    "REPORT_CANONICAL_V2_GLOBAL":            ("DISABLED", "Global kill switch: if DISABLED, ALL canonical v2 changes fall back to old behavior", "2025-12-01"),
    # ── Batch 13-15 Fix ────────────────────────────────────────────────────────
    "PROFIT_SETTINGS_RECONCILIATION_SAFE_V2":("ENABLED",  "profit-settings/reconciliation: .get('diagnostic',{}) instead of KeyError→520", "2025-12-01"),
    # ── Dashboard Widgets (Feb 2026) ─────────────────────────────────────────
    "FF_DASH_SUMMARY_V1":                 ("ENABLED", "Summary Card v1: /api/dashboard/company-report/summary_v1 — canonical Part-B wrapper. Rollback = disable flag.", "2026-02-28"),
    "FF_DASH_CURRENT_STATUS_V1":           ("DISABLED", "Alias for Part-B Summary: GET /api/dashboard/company-report/current_status_v1. Rollback=disable flag.", "2026-02-28"),

    # ── Company Insights (Feb 2026) ──────────────────────────────────────────
    "FF_DASH_INSIGHTS_V1":               ("ENABLED", "Company Insights v1: GET /api/dashboard/company-insights/insights_v1. Born-versioned KPI module. Rollback=disable flag.", "2026-02-28"),
    "FF_DASH_INSIGHTS_REGISTRY_V1":      ("ENABLED", "Company Insights Registry v1: GET /api/dashboard/company-insights/insights_registry_v1. 0 DBQ. Rollback=disable flag.", "2026-02-28"),
    "FF_DASH_INSIGHTS_V1_REALDATA_S1":   ("ENABLED", "Insights v1 real data compute: financial_summary section only. Wraps compute_partb_site_table(). Rollback=disable flag.", "2026-02-28"),
    "FF_DASH_INSIGHTS_V1_REALDATA_S2":   ("ENABLED", "Insights v1 real data compute: financial_kpis section. Shares Part-B call with S1. Rollback=disable flag.", "2026-02-28"),
    "FF_DASH_INSIGHTS_V1_REALDATA_O1":   ("ENABLED", "Insights v1 real data compute: operational_summary section. Shares Part-B + 4 count queries. Rollback=disable flag.", "2026-02-28"),
    "FF_DASH_INSIGHTS_V1_REALDATA_O2":   ("ENABLED", "Insights v1 real data compute: operational_kpis section. 9 KPIs (#22-30). Rollback=disable flag.", "2026-02-28"),
    "FF_DASH_INSIGHTS_V1_REALDATA_A1":   ("ENABLED", "Insights v1 real data compute: adhoc_summary section. 5 KPIs (#31-35). Rollback=disable flag.", "2026-02-28"),
    "FF_DASH_INSIGHTS_V1_REALDATA_A2":   ("ENABLED", "Insights v1 real data compute: adhoc_kpis section. 6 KPIs (#36-41). Rollback=disable flag.", "2026-02-28"),

    # ── S-KPI2: Schema write-path flags (Feb 2026) ───────────────────────────
    "FF_BILL_DUE_DATE_V1":                ("ENABLED",  "Auto-populate due_date on bill create/update if missing (defaults to bill_date). Rollback=disable flag.", "2026-02-28"),
    "FF_BILL_RETENTION_AMOUNT_V1":        ("ENABLED",  "Accept and persist retention_amount (float, default 0) on bill create/update. Rollback=disable flag.", "2026-02-28"),
    "FF_PARTY_SECURITY_DEPOSIT_V1":       ("ENABLED",  "Accept and persist security_deposit_amount (float, default 0) on party create/update. Rollback=disable flag.", "2026-02-28"),

    # ── S-KPI3: Schema backfill (Feb 2026) ───────────────────────────────────
    "FF_KPI_SCHEMA_BACKFILL_V1":          ("DISABLED", "Admin backfill job: populate due_date/retention_amount on bills + security_deposit_amount on parties. Rollback=disable flag + $unset.", "2026-02-28"),

    # ── S-KPI4: Schema KPI compute (Feb 2026) ─────────────────────────────
    "FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1": ("ENABLED", "Insights v1: enable 4 schema KPIs (#31 retention_money, #34 security_deposit, #35 overdue_bills_count, #37 overdue_amount). Rollback=disable flag.", "2026-02-28"),

    # ── Site Lifecycle V1 (Feb 2026) ──────────────────────────────────────
    "SITE_INACTIVE_MONEY_COUNTED_V1":      ("ENABLED",  "Site status never hides money: inactive sites stay in every report total, entries stay open, only new photos are blocked. Rollback=DISABLED (old: active sites only).", "2026-11-19"),
    "FF_SITE_LIFECYCLE_V1":               ("ENABLED",  "Site lifecycle: active/inactive/archived. Blocks writes on non-active sites (409). Rollback=disable flag.", "2026-02-28"),

    # ── S10A Report Sections v1 (Feb 2026) ───────────────────────────────────
    "FF_REPORT_SECTIONS_V1":              ("DISABLED", "S10A KPI 31-45: monthly_trend, outstanding, expense_analysis, stock_overview endpoints. Rollback=disable flag.", "2026-02-28"),

    # ── B2-B SSOT Canonicalization (Mar 2026) ─────────────────────────────────
    "CANON_PAYABLES_V1":                   ("DISABLED", "B2-B: SSOT canonical payables wrapper for detailed-analysis. Runs parity shadow when SHADOW. Returns canonical when ENABLED. Rollback=disable flag.", "2026-03-04"),

    # ── S3: profit_engine → oracle.py refactor (Mar 2026) ─────────────────────
    "S3_PROFIT_ENGINE_ORACLE_V1":          ("ENABLED", "profit_engine: delegates to oracle.py canonical_snapshot when checked=all. SHADOW=log diff, DISABLED=old only, ENABLED=use oracle.", "2026-03-05"),

    # ── S3: Pipeline drift fixes (Mar 2026) ────────────────────────────────────
    "S3_PIPELINE_EXCLUDE_TRANSFERS_V1":    ("ENABLED",  "report_pipelines: exclude site_transfer_bill from all bill aggregations (money_summary, due_summary, supplier_due, site_snapshot).", "2026-03-05"),
    "S3_LEGACY_EXPORT_CANONICAL_V1":       ("ENABLED",  "reports_legacy: dues-summary Excel export uses canonical logic (excl transfers + correct OB).", "2026-03-05"),

    # ── S0: Env Drift Immunity (Mar 2026) ─────────────────────────────────────
    "S0_STRICT_BACKEND_MATCH":             ("ENABLED", "Frontend startup guard: validate /api/health host match. DISABLED=no check, ENABLED=block on mismatch.", "2026-03-05"),

    # ── Future flags (template) ──────────────────────────────────────────────
    # "REPORT_XYZ_CANONICAL_V2":             ("DISABLED", "Description", "YYYY-MM-DD"),

    # ── Core Masters Audit Flags (Mar 2026) ────────────────────────────────
    "FF_SERVER_VALIDATE_GRAND_TOTAL_V1":    ("ENABLED",  "E001: Server-side bill grand_total recalculation + tolerance check. Rollback=disable flag.", "2026-03-01"),
    "FF_BILL_TYPES_MASTER_V1":              ("ENABLED",  "A015: bill_types collection + CRUD API + auto-seed. Rollback=disable flag.", "2026-03-01"),
    "FF_VALIDATE_PARTY_TYPE_V1":            ("ENABLED",  "A007: Validate party_type against party_types collection on create/update. Rollback=disable flag.", "2026-03-01"),
    "FF_DYNAMIC_PARTY_TYPES_V1":            ("ENABLED",  "C001: get_party_type_codes() helper replaces hardcoded type arrays. Rollback=disable flag.", "2026-03-01"),
    "FF_VALIDATE_TXN_TYPES_V1":             ("ENABLED",  "D001: Validate party_type/bill_type/payment_type on transaction create. Rollback=disable flag.", "2026-03-01"),
    "FF_COMPLETE_LEDGER_V1":                ("ENABLED",  "D016: Ledger includes salary/loans/advances entries. Rollback=disable flag.", "2026-03-01"),
    "FF_MASTERS_SHARED_DB_V1":              ("ENABLED",  "B001: masters.py now uses shared deps.py DB + cached auth. Rollback=restore local client.", "2026-03-01"),
    "FF_MASTERS_INDEXES_V1":                ("ENABLED",  "H001: Compound indexes on all master collections. Rollback=dropIndex.", "2026-03-01"),
    "FF_VALIDATE_MASTER_FK_V1":             ("ENABLED",  "A007-A030: FK validation on master fields (unit, category, site, party). Rollback=disable flag.", "2026-03-01"),
    "FF_PROJECT_LIFECYCLE_V1":              ("ENABLED",  "A016/F002: Project lifecycle management (active/completed/on_hold/archived). Rollback=disable flag.", "2026-03-01"),
    "FF_VALIDATE_FORMAT_V1":                ("ENABLED",  "A036-A040: Format validation for IFSC/GSTIN/PAN/account_no/phone. Rollback=disable flag.", "2026-03-01"),
    "FF_VALIDATE_UNIQUENESS_V1":            ("ENABLED",  "A033-A035: Unique code enforcement for projects/sites/items. Rollback=disable flag.", "2026-03-01"),
    "FF_AUTO_UPDATE_LAST_RATE_V1":          ("DISABLED", "E037 retired 2026-11-19: item_supplier_mappings removed; last rate now read from the party's own bills/challans.", "2026-03-01"),
    "FF_STOCK_UNIT_FAMILY_V1":              ("ENABLED",  "Stock kept in the unit family's base unit (kg/quintal/tonne add up); units without a base are separate stock lines. Rollback=disable flag.", "2026-11-19"),

    # ── Performance V2 flags (Feb 2026) — MASTER PROMPT Stage Gates ──
    "perf_v2_shell":               ("ENABLED",  "Stage 1: route-level lazy loading + skeleton shells", "2026-02-26"),
    "perf_v2_virtualize_tables":   ("ENABLED", "Stage 2: virtualized table/list rendering", "2026-02-26"),
    "perf_v2_api_pagination":      ("ENABLED", "Stage 3: API pagination + field selection", "2026-02-26"),
    "perf_v2_cache_dashboard":     ("ENABLED",  "Stage 5: dashboard stats cache", "2026-02-26"),
    "perf_v2_cache_reports":       ("ENABLED",  "Stage 5: report endpoint cache", "2026-02-26"),

    # ── Backend Safe Patch v1 (Feb 2026) — additive only, default DISABLED ──
    # Fix A: Ledger entries get entity_id/entity_type when include_links=true
    "FF_LEDGER_INCLUDE_LINKS":    ("ENABLED",  "Ledger GET: add entity_id+entity_type per entry when include_links=true", "2026-02-25"),
    # Fix B: Ledger summary gets due_amount/advance_amount/settlement_status (derived)
    "FF_LEDGER_DUE_ADV_SUMMARY":  ("ENABLED",  "Ledger summary: add due_amount/advance_amount/settlement_status (derived from closing_balance)", "2026-02-25"),
    # Fix C: List remarks already present — flag is no-op marker for audit
    "FF_LIST_REMARKS_EXPOSE":     ("ENABLED",  "List bills/challans/payments: remarks already in serializer — confirmed Feb 2026", "2026-02-25"),
    # Fix D: File serve endpoint hardened with Content-Type + Content-Disposition
    "FF_FILES_AUTH_HARDEN":       ("ENABLED",  "GET /api/files: set proper Content-Type + Content-Disposition headers", "2026-02-25"),
    # Dashboard Materialization (Safety Lock A — starts DISABLED)
    "FF_DASHBOARD_MATERIALIZED":  ("ENABLED",  "Dashboard: read from daily_summary collection instead of live aggregations. Enable after Lock-B dual-run passes for 7 days.", "2026-02-25"),
    # Dashboard Dual-Run Check (Safety Lock B — starts DISABLED)
    "FF_DASHBOARD_DUAL_RUN_CHECK": ("DISABLED", "Dashboard: run both materialized and live queries, compare results, log discrepancies", "2026-02-26"),
    # Report Aggregation Mode — Phase R3 Shadow Mode
    # Global mode: max = shadow (never global ON)
    "REPORTS_AGG_MODE":           ("off",      "Global mode: off|shadow. Never set to 'on' globally. Use per-endpoint RPT_<slug>_MODE.", "2026-02-25"),
    # Per-endpoint modes (all start OFF — only enable after 7-day shadow + 0 diff gate)
    # Format: RPT_<SLUG>_MODE = off|shadow|on
    "RPT_MONEY_SUMMARY_MODE":     ("shadow",   "RPT-W02 company/money-summary: off|shadow|on", "2026-02-25"),
    "RPT_NET_PROFIT_MODE":        ("shadow",   "RPT-W01 company/net-profit: off|shadow|on", "2026-02-25"),
    "RPT_DETAILED_ANALYSIS_MODE": ("shadow",   "RPT-W03 company/detailed-analysis: off|shadow|on", "2026-02-25"),
    "RPT_DUE_SUMMARY_MODE":       ("shadow",   "RPT-W04 suppliers/due-summary: off|shadow|on", "2026-02-25"),
    "RPT_MONEY_SNAPSHOT_MODE":    ("shadow",   "RPT-W05 sites/money-snapshot: off|shadow|on", "2026-02-25"),
    "RPT_EXPENSE_SUMMARY_MODE":   ("shadow",   "RPT-W06 expense-reports/summary: off|shadow|on", "2026-02-25"),
    "RPT_INV_VALUATION_MODE":     ("shadow",   "RPT-W07 inventory-reports/valuation: off|shadow|on", "2026-02-25"),
    "RPT_BILLS_DETAIL_MODE":      ("shadow",   "RPT-W08 detailed-reports/bills: off|shadow|on", "2026-02-25"),
    "RPT_FINANCIAL_SUMMARY_MODE": ("shadow",   "RPT-W09 reports/financial/summary: off|shadow|on", "2026-02-25"),
    "RPT_TRANSFER_SUMMARY_MODE":  ("shadow",   "RPT-W10 site-transfer-reports/summary: off|shadow|on", "2026-02-25"),
    "RPT_SALARY_CTC_MODE":        ("shadow",   "RPT-W11 salary-v2/ctc-reports/month-wise: off|shadow|on", "2026-02-25"),
    "RPT_ROZNAMCHA_WALLETS_MODE": ("shadow",   "RPT-W12 roznamcha-reports/wallet-balances: off|shadow|on", "2026-02-25"),
    # ── Phase R3 Batch Migration (Feb 2026) — All reports start in SHADOW mode ──
    "RPT_SUPPLIER_DUE_SUMMARY_MODE": ("shadow", "RPT-A1 suppliers/due-summary: off|shadow|on", "2026-02-26"),
    "RPT_SITE_MONEY_SNAPSHOT_MODE":  ("shadow", "RPT-B1 sites/money-snapshot: off|shadow|on", "2026-02-26"),
    "RPT_SITE_COST_SPLIT_MODE":      ("shadow", "RPT-B2 sites/cost-split: off|shadow|on", "2026-02-26"),
    "RPT_SITE_DUE_SNAPSHOT_MODE":    ("shadow", "RPT-B4 sites/due-snapshot: off|shadow|on", "2026-02-26"),
    "RPT_SITE_UNCHECKED_MODE":       ("shadow", "RPT-B5 sites/unchecked-control: off|shadow|on", "2026-02-26"),
    "RPT_PARTY_SUMMARY_MODE":        ("shadow", "RPT-C1 people/party-summary: off|shadow|on", "2026-02-26"),
    "RPT_WHERE_MONEY_WENT_MODE":     ("shadow", "RPT-D4 company/where-money-went: off|shadow|on", "2026-02-26"),
    "RPT_CASHFLOW_MODE":             ("shadow", "RPT-D5 company/cashflow: off|shadow|on", "2026-02-26"),
    "RPT_PAYMENT_SUMMARY_MODE":      ("shadow", "RPT-E1 payments/summary: off|shadow|on", "2026-02-26"),
    "RPT_PAYMENTS_BY_TYPE_MODE":     ("shadow", "RPT-E3 payments/by-party-type: off|shadow|on", "2026-02-26"),
    "RPT_DUE_VS_PAID_MODE":          ("shadow", "RPT-E4 payments/due-vs-paid: off|shadow|on", "2026-02-26"),
    "seed_center":                    ("ENABLED", "Seed Center: Golden Dataset Wizard for staging/regression", "2026-02-28"),
    "perf_v2_virtualize_tables_lists":  ("DISABLED", "Virtualization for list pages (items/parties) — OFF: pagination max=200 sufficient", "2026-02-28"),
    "perf_v2_virtualize_tables_ledger": ("ENABLED", "Virtualization for ledger/long statements — ON with safe icon rendering", "2026-02-28"),
    "kpi_fast_path":                  ("ENABLED", "KPI Fast Path: single /kpi/pack endpoint replaces 3 serial dashboard calls", "2026-02-26"),
    "kpi_cache":                      ("ENABLED", "KPI Cache: caching layer for KPI pack responses, TTL 60s", "2026-02-26"),
    "ui_shell_v2":                    ("ENABLED", "UI Shell v2: lazy charts, route prefetch, sidebar hover prefetch, memoized KPI cards", "2026-02-26"),
    "client_protect_v1":              ("DISABLED", "Safety-net: per-client throttling for HEAVY endpoints on app-api. OFF by default.", "2026-02-26"),
    # ── STEP 8D: Read Replica Routing ──
    "db_replica_reads":               ("DISABLED", "Route HEAVY GET reads (app-api) to read replica. Requires READ_REPLICA_URL env. OFF by default.", "2026-02-26"),
    # ── STEP 9+: Post-Deploy Stability Pack ──
    "warmup_v1":                      ("ENABLED",  "S9: Auto-warmup on deploy (read-only GETs, erp-api first).", "2026-02-26"),
    "readiness_v1":                   ("ENABLED",  "S9: Readiness gate /api/readyz returns 503 until warmup done.", "2026-02-26"),
    "hot_cache_v1":                   ("DISABLED", "S9B: In-process TTL cache for KPI/masters GET (30-60s, key=company+endpoint+params).", "2026-02-26"),
    "pool_guard_v1":                  ("DISABLED", "S9C: Log pool wait >50ms + DB statement timeout guardrail.", "2026-02-26"),
    "release_gates_v1":               ("DISABLED", "S9D: Release gates SOP enforcement (warmup→readiness→smoke→stage6→p95).", "2026-02-26"),
    "observability_v1":               ("ENABLED",  "S9E: Dev-mode /api/metrics endpoint + deploy marker logs.", "2026-02-26"),
    # ── STEP 9G-9N: DB Foundations for World-Best Reports ──
    "snapshot_v1":                    ("DISABLED", "S9G: Materialized snapshot framework for heavy report pre-computation.", "2026-02-26"),
    "report_job_v1":                  ("DISABLED", "S9K: Async report job foundation (DB-backed worker, dedup, rate-limited).", "2026-02-26"),
    "replica_drill_v1":              ("DISABLED", "S9J: Read replica drill for app-api heavy GETs.", "2026-02-26"),
    "retention_v1":                   ("DISABLED", "S9M: Data retention/archive for high-growth collections (DRY-RUN only).", "2026-02-26"),
    "hint_v1":                        ("DISABLED", "S9L: Pipeline hint system for predictable index usage.", "2026-02-26"),
    # ── Scale plan 11 Dec 2026 (Phase 1 E): measured bottlenecks, each off -> SHADOW -> CANARY (20% of companies) -> ENABLED ──
    "COMPANY_INDEXES_V1":             ("ENABLED",  "Scale: a company-first index on every company collection that was read with a full scan (built once at server start); answers unchanged", "2026-12-11"),
    "FAIR_SHARE_V1":                  ("ENABLED",   "Fairness: per server process a company runs one heavy report at a time and at most 2 heavy reports run together, so one company's big reports never slow other companies' screens", "2026-12-11"),
    "REPORT_LANE_V1":                 ("CANARY",  "Fairness: heavy reads (found by FAIR_SHARE_V1) are answered by a helper process running the same app, so big reports never hold up routine screens", "2026-12-11"),
    "READ_REPLAY_V1":                 ("ENABLED",   "Speed: a screen read that met someone's save is read again by the server (after the save, max 2 times) instead of the phone waiting 2 s; same consistent answers", "2026-12-11"),
    "SHARED_REDIS_V1":                ("DISABLED", "Redis for shared state / report cache (owner: off by default). Even ENABLED it is used only when it answers in under REDIS_MAX_RTT_MS.", "2026-12-09"),
    # ── Plan 10 Dec: the two new money rules each behind its own switch (FLAG_<NAME>=DISABLED + restart = the old rule back, nothing saved changes) ──
    "HELD_TIME_EXTENSION_V1":         ("ENABLED",  "Owner 9 Dec: a Time Extension marked 'held' is neither income nor kharcha until it comes back / is zabt (Tally: asset). DISABLED = every Time Extension is the old penalty (kharcha on the receipt date)", "2026-12-10"),
    "SALARY_TDS_TALLY_V1":            ("ENABLED",  "Owner 10 Dec: the CA Tally file has a Salary TDS Journal (Salary Dr / TDS Payable Cr) on the day the slip's salary is first paid. Business books never change. DISABLED = no Salary TDS Journal", "2026-12-10"),
    "DUES_BOOK_CACHE_V1":             ("ENABLED",  "Speed: the Dues & Advance Book (and the Home dues card) answer is kept for 3 minutes per person + filters; any save in the company makes a fresh one (key carries the save revision). SHADOW = answer fresh, compare with the kept copy", "2026-12-10"),
    "SHOWCASE_SHARE_V1":              ("ENABLED",  "Speed: on the Home showcase the insights and dues figures read the same party positions once per request (same function, same moment); DISABLED/SHADOW = each reads its own", "2026-12-10"),
    "POSITIONS_FAST_V1":              ("ENABLED",  "Speed after a save: party positions from the very beginning (Dues Book, Dues card, Home) read each lender / other ledger once instead of twice (nothing exists before the beginning). SHADOW = read both and compare", "2026-12-10"),
    "PREWARM_V1":                     ("CANARY",   "Speed after a save: the Home / Dues Book / Company Analysis reads opened in the last 20 minutes are asked again in the background through the app's own front door, so the next open is ready. SHADOW/DISABLED = not asked", "2026-12-10"),
    "ONE_TRIP_ACCESS_V1":             ("ENABLED",   "Speed: user + grants + Emergency Lock + read revision + save lock read in one database command per request (was five); same rows, same checks", "2026-12-11"),
}


# ─────────────────────────────────────────────────────────────────────────────
# FREEZE LIST — modules that must never be modified
# ─────────────────────────────────────────────────────────────────────────────
FREEZE_LIST = [
    "real_stock_status",
    "salary_v2",
    "salary",
    "site_transfers",
    "p2",
    "roznamcha",
    "transactions_bills",
    "transactions_payments",
    "company_report_kpis",
    "ledgers",
    "other_expenses",
    "loans_v2",
]


def flag_enabled(flag_name: str, company_id: str = None) -> bool:
    """
    Returns True if the flag is ENABLED or CANARY.
    SHADOW always returns False (old path) but logs diff context.
    DISABLED always returns False.
    """
    entry = FLAG_REGISTRY.get(flag_name)
    if entry is None:
        logger.warning(f"[FeatureFlag] Unknown flag: {flag_name} — defaulting to DISABLED")
        return False
    state = flag_state(flag_name)
    if state == "ENABLED":
        return True
    if state == "CANARY":
        return True  # In production, use hash(company_id) % 10 < 2 for 20% canary
    if state == "SHADOW":
        # Shadow: run but don't return new result — caller handles this
        return False
    # DISABLED
    return False


def flag_mode(flag_name: str, company_id: str = None) -> str:
    """Scale switches: 'old' | 'shadow' (run both, answer old) | 'new'. CANARY = the same stable 20% of companies always."""
    state = flag_state(flag_name)
    if state == "ENABLED":
        return "new"
    if state == "SHADOW" and _in_bundle(flag_name):
        return "old"   # the bundle's quiet check samples 1 in 10 opens; no double work on every open
    if state == "SHADOW":
        return "shadow"
    if state == "CANARY":
        if flag_name in CANARY_COUNT or flag_name in CANARY_CODES:   # owner 9 Dec: a fixed set of companies, picked once at server start
            return "new" if company_id in _canary_sets.get(flag_name, ()) else "old"
        return "new" if company_id and _rank(flag_name, company_id) % 100 < 20 else "old"
    return "old"


CANARY_COUNT = {"REPORT_LANE_V1": 20}
CANARY_CODES = {name: ("ST7301", "WA2606") for name in ("PREWARM_V1", "POSITIONS_FAST_V1", "SHOWCASE_SHARE_V1", "DUES_BOOK_CACHE_V1")}   # plan 10 Dec: CANARY = the two test companies only


def _in_bundle(flag_name):
    import speed_rollout
    return flag_name in speed_rollout.BUNDLE
_canary_sets = {}


def _rank(flag_name, company_id):
    import hashlib
    return int(hashlib.sha256(f"{flag_name}:{company_id}".encode()).hexdigest()[:8], 16)


async def load_canary_sets(db):
    """Startup: each counted canary = the same N companies on every server copy (lowest stable hash of the company id)."""
    ids = await db.companies.distinct("id", {"is_deleted": {"$ne": True}})
    for flag_name, count in CANARY_COUNT.items():
        _canary_sets[flag_name] = frozenset(sorted(ids, key=lambda cid: _rank(flag_name, cid))[:count])
        logger.info("FLAGS|%s canary companies %d of %d", flag_name, len(_canary_sets[flag_name]), len(ids))
    for flag_name, codes in CANARY_CODES.items():
        _canary_sets[flag_name] = frozenset(await db.companies.distinct("id", {"code": {"$in": list(codes)}, "is_deleted": {"$ne": True}}))


STATES = ("DISABLED", "SHADOW", "CANARY", "ENABLED")


def flag_state(flag_name: str) -> str:
    """Return raw state string: DISABLED/SHADOW/CANARY/ENABLED. Env FLAG_<NAME>=DISABLED (etc.) overrides the code: a rollback without a code change."""
    entry = FLAG_REGISTRY.get(flag_name)
    if entry is None:
        return "DISABLED"
    override = (os.environ.get(f"FLAG_{flag_name}") or "").strip().upper()
    if override in STATES:
        return override
    import speed_rollout
    return speed_rollout.current() if flag_name in speed_rollout.BUNDLE else entry[0]   # plan 10 Dec: runtime switch + quiet check


def is_frozen(module_name: str) -> bool:
    """Returns True if a module is in the freeze list."""
    return module_name in FREEZE_LIST


def get_flag_status() -> dict:
    """Return all flags and their current states — for admin/audit endpoint."""
    return {
        flag: {"state": entry[0], "description": entry[1], "added": entry[2]}
        for flag, entry in FLAG_REGISTRY.items()
    }

