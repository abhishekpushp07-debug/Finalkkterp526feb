# Site Pe ERP — Dropdown Exemptions Register

> **Rule:** Every form dropdown that MUST remain single-select is documented here.
> Adding a dropdown to this register requires a justification.
> Any future attempt to convert an exempt dropdown to multi-select must first remove it from this register with owner approval.

---

## Exemption Principles

1. **Singular Foreign Key (FK):** A field that stores exactly one ID (site_id, supplier_id, bank_account_id) for a create/update operation. Making it multi would require a schema change and data model refactor.
2. **Enum / Classification:** A field where exactly one value is required (bill_type, payment_mode, salary_type). Multi-select would corrupt the record.
3. **Ordered Operation:** A field where the order or singularity is semantically required (from_site → to_site transfer).
4. **Period Preset:** Mutually exclusive time presets (this month / this year) — only one can be active.
5. **WP Stage per Line:** Each line item in a work programme gets exactly one stage.

---

## Exempt Dropdowns (Must Stay Single-Select)

| ID | Module | Screen | Field Label | Field Key | Reason Code | Notes |
|---|---|---|---|---|---|---|
| EX-001 | Adjustment | AdjustmentFormPage | Site | site_id | FK | Singular site for this adjustment record |
| EX-002 | Adjustment | AdjustmentFormPage | Adjustment Type | adjustment_type | ENUM | Single type per adjustment |
| EX-003 | BG Form | BGPage (modal) | Site | site_id | FK | Singular site for BG record |
| EX-004 | BG Form | BGPage (modal) | Bank | bank_account_id | FK | One bank account per BG |
| EX-005 | BG Form | BGPage (modal) | Linked FD | linked_fd_id | FK | One FD per BG |
| EX-006 | BG Form | BGPage (modal) | Charge Type | charge_type | ENUM | Single charge type per entry |
| EX-007 | Bill Form | BillFormPage | Bill Type | bill_type | ENUM | Single classification per bill |
| EX-008 | Bill Form | BillFormPage | Site | site_id | FK | One site per bill |
| EX-009 | Bill Form | BillFormPage (line) | WP Stage | wp_stage_id | FK | One stage per line item |
| EX-010 | Bill Form | BillFormPage | Discount Type | discount_type | ENUM | Single discount mode per bill |
| EX-011 | Challan Form | ChallanFormPage | Site | site_id | FK | One site per challan |
| EX-012 | Challan Form | ChallanFormPage (line) | WP Stage | wp_stage_id | FK | One stage per line item |
| EX-013 | Challan Form | ChallanFormPage | Discount Type | discount_type | ENUM | Single discount mode per challan |
| EX-014 | Consumption Form | ConsumptionFormPage | Site | site_id | FK | One site per consumption record |
| EX-015 | Expense Form | ExpenseFormPage | Site | site_id | FK | One site per expense entry |
| EX-016 | Expense Form | ExpenseFormPage | Category | category | ENUM | Single expense category |
| EX-017 | Expense Form | ExpenseFormPage | Bank | bank_account_id | FK | One bank per expense payment |
| EX-018 | FD Form | FDPage (modal) | Site | site_id | FK | One site per FD record |
| EX-019 | FD Form | FDPage (modal) | Bank | bank_account_id | FK | One bank per FD |
| EX-020 | GRN Form | GRNFormPage | Site | site_id | FK | One site per GRN |
| EX-021 | Items | ItemsPage (form) | Unit | unit | ENUM | Single unit of measurement per item |
| EX-022 | Items | ItemsPage (form) | Category | category | ENUM | Single category per item |
| EX-023 | Loans | LoansPage (form) | Lender Bank | lender_bank_id | FK | One bank per loan |
| EX-024 | Loans | LoansPage (form) | Lender Party | lender_party_id | FK | One party per loan |
| EX-025 | Loans | LoansPage (form) | Interest Frequency | interest_frequency | ENUM | Single frequency (monthly/quarterly) |
| EX-026 | Loans | LoansPage (form) | Day Count Convention | day_count_convention | ENUM | Single convention per loan |
| EX-027 | Mappings | MappingsPage (form) | Item | item_id | FK | One item per mapping |
| EX-028 | Mappings | MappingsPage (form) | Supplier | supplier_party_id | FK | One supplier per mapping |
| EX-029 | Mappings | MappingsPage (form) | Unit | unit_id | FK | One unit per mapping |
| EX-030 | Masters | MastersPage (form) | Unit Type | unit_type | ENUM | Single type per master |
| EX-031 | Masters | MastersPage (form) | Vehicle Type | vehicle_type | ENUM | Single type per vehicle |
| EX-032 | Masters | MastersPage (form) | Owner Type | owner_type | ENUM | Single owner type |
| EX-033 | Masters | MastersPage (form) | Equipment Type | equipment_type | ENUM | Single type per equipment |
| EX-034 | Other Income | OtherIncomePage (form) | Site | site_id | FK | One site per income entry |
| EX-035 | Other Income | OtherIncomePage (form) | Income Source | income_source | ENUM | Single source per entry |
| EX-036 | Other Income | OtherIncomePage (form) | Payment Mode | payment_mode | ENUM | Single payment mode |
| EX-037 | Outstanding Receivables | OutstandingReceivablesPage (form) | Party Type | party_type | ENUM | Single classification per entry |
| EX-038 | Outstanding Receivables | OutstandingReceivablesPage (form) | Site | site_id | FK | One site per entry |
| EX-039 | P2 Deal Detail | P2DealDetailPage (form) | Payment Mode | mode | ENUM | Single mode per receipt |
| EX-040 | P2 Deal Form | P2DealFormPage | Commission Type | commission_type | ENUM | Single commission model |
| EX-041 | Payment Form | PaymentFormPage | Payment Type | payment_type | ENUM | Single payment type per transaction |
| EX-042 | Payment Form | PaymentFormPage | Site | site_id | FK | One site per payment |
| EX-043 | Payment Form | PaymentFormPage | Bank | bank_account_id | FK | One bank per payment |
| EX-044 | Receipt Form | ReceiptFormPage | Payment Mode | payment_mode | ENUM | Single mode per receipt |
| EX-045 | Receipt Form | ReceiptFormPage | Bank | bank_account_id | FK | One bank per receipt |
| EX-046 | Receipt Form | ReceiptFormPage | Site | site_id | FK | One site per receipt |
| EX-047 | Roznamcha Ledger | RoznamchaLedgerPage (form) | To Wallet | to_wallet_id | FK | One wallet per transfer |
| EX-048 | Roznamcha Ledger | RoznamchaLedgerPage (form) | Category | category | ENUM | Single expense category |
| EX-049 | Roznamcha Ledger | RoznamchaLedgerPage (form) | Site | site_id | FK | One site per expense |
| EX-050 | Roznamcha Ledger | RoznamchaLedgerPage (form) | Payment Mode | payment_mode | ENUM | Single mode per expense |
| EX-051 | Roznamcha Transfer | RoznamchaTransferPage | From Wallet | from_wallet_id | FK | One source wallet per transfer |
| EX-052 | Roznamcha Transfer | RoznamchaTransferPage | To Wallet | to_wallet_id | FK | One dest wallet per transfer |
| EX-053 | Salary Entry | SalaryEntryPage (form) | Payment Mode | payment_mode | ENUM | Single mode per payment |
| EX-054 | Salary Entry | SalaryEntryPage (form) | Bank | bank_account_id | FK | One bank per salary payment |
| EX-055 | Salary Entry | SalaryEntryPage (form) | Override Site | override_site_id | FK | Optional single site override |
| EX-056 | Salary Module | SalaryModulePage (form) | Salary Type | salary_type | ENUM | Single type per staff record |
| EX-057 | Salary Module | SalaryModulePage (form) | Site Allocation | site_id | FK | One site per allocation row |
| EX-058 | Salary Module | SalaryModulePage (form) | Payment Mode | payment_mode | ENUM | Single mode per payment |
| EX-059 | Salary Module | SalaryModulePage | Selected Staff | selectedStaff | SINGULAR | View staff ledger — one staff at a time by design |
| EX-060 | Site Transfer Form | SiteTransferFormPage | Source Site | source_site_id | FK + ORDERED | Transfer requires exactly one source |
| EX-061 | Site Transfer Form | SiteTransferFormPage | Destination Site | destination_site_id | FK + ORDERED | Transfer requires exactly one destination |
| EX-062 | Site Transfer Form | SiteTransferFormPage (line) | WP Stage | wp_stage_id | FK | One stage per line item |
| EX-063 | Site Transfer Form | SiteTransferFormPage (line) | Adjustment Type | adjustment_type | ENUM | Single type per line |
| EX-064 | Stock Count Form | StockCountPage | Site (form) | formSiteId | FK | One site per stock count session |
| EX-065 | Transfer Form | TransferFormPage | From Site | from_site_id | FK + ORDERED | Transfer requires exactly one source |
| EX-066 | Transfer Form | TransferFormPage | To Site | to_site_id | FK + ORDERED | Transfer requires exactly one destination |
| EX-067 | Users | UsersPage | Designation | selectedDesignation | SINGULAR | View staff by designation — one at a time |
| EX-068 | Wallet Setup | WalletSetupPage | Wallet Type | wallet_type | ENUM | Single type per wallet |
| EX-069 | Wallet Setup | WalletSetupPage | Owner | owner_id | FK | One owner per wallet |
| EX-070 | WP Material Planning | WP_MaterialPlanningPage | Stage | stageId | SINGULAR | Work programme — one stage at a time |
| EX-071 | WP Overview | WP_OverviewPage | Site | siteId | SINGULAR | Main work programme site switcher — one site at a time |
| EX-072 | WP Stage Detail | WP_StageDetailPage | Prereq Type | prereqForm.type | ENUM | Single prerequisite type per entry |
| EX-073 | WP Template | WP_TemplatePage | Source Site | saveSiteId | FK | Critical operation — one source |
| EX-074 | WP Template | WP_TemplatePage | Target Site | applySiteId | FK | Critical operation — one target |
| EX-075 | Parties | PartiesPage (form) | (form fields) | - | FK/ENUM | All party create fields are singular |
| EX-076 | Bills Filter | BillsPage | Checked Status | checked_status | DEFER | 2 options only — multi adds no value |
| EX-077 | Challans Filter | ChallansPage | Checked Status | checked_status | DEFER | 2 options only |
| EX-078 | Reports Center | ReportsCenterPage | Period | period | PERIOD_PRESET | Mutually exclusive presets |
| EX-079 | Simple Reports | SimpleReportsPage | Limit | limit | NUMERIC | Numeric limit is singular by definition |
| EX-080 | Loans | LoansPage | Period Filter | periodFilter | PERIOD_PRESET | Mutually exclusive period presets |

---

## Reason Code Legend

| Code | Meaning |
|---|---|
| FK | Foreign Key — singular reference required by DB schema |
| ENUM | Enumerated value — single selection required by business logic |
| ORDERED | Directional operation (from/to) — singularity is semantically required |
| SINGULAR | One-at-a-time UX by design (staff viewer, site switcher) |
| PERIOD_PRESET | Mutually exclusive time presets |
| NUMERIC | Numeric value — cannot be multi |
| DEFER | Technically possible but not valuable (2 options only, etc.) |

---

## Revisit Policy

- **FK fields:** Can be revisited ONLY if the DB schema is updated to support multi-relation (e.g., bill can be for multiple sites). Requires schema migration + backend approval.
- **ENUM fields:** Can be revisited if the business rule changes to allow multiple values.
- **DEFER fields:** Can be promoted to CONVERT at any phase if the business requests it.

---

## Drift Rule

If a new single-select is added to the frontend:
1. It MUST appear in `dropdown_inventory.json` within the same PR.
2. If it is a filter → set `conversion_candidate: YES` and assign a phase.
3. If it is a form field → add an entry to this file with reason code.
4. If neither is done → CI will flag it as undocumented.
