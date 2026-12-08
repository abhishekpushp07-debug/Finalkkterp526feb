"""Section access (Step 7): the main sections of the app as plain ticks over the registered permission keys.
Each section opens into its parts (sub-sections): a tick on the section gives every part, and any part can be taken away."""
from .catalog import CATALOG

COLUMNS = {"view": ("view",), "add": ("create",), "edit": ("edit", "delete"), "check": ("approve",), "export": ("export",)}
# section -> features ("module.feature"); the names match Employee Tracking's main sections.
SECTIONS = {
    "Dashboard": ("reports.dashboard", "reports.kpi", "operations.user"),
    "Challans": ("operations.challan", "reports.challan_register", "operations.labour_register", "operations.labour_deal", "operations.trip_register", "operations.kiraya_register", "operations.fee_register", "operations.govt_demand"),
    "Bills": ("finance.bill", "reports.bill_register", "operations.supplier_settlements"),
    "Payments": ("finance.payment", "reports.payment_register", "reports.dues_summary"),
    "Receipts & Income": ("finance.receipt", "operations.other_income", "operations.outstanding"),
    "Expenses & Daily Kharch": ("finance.expense", "operations.other_expenses", "finance.roznamcha", "reports.expense_register", "reports.expense_reports", "reports.roznamcha_reports",
                                "reports.cash_day_book"),
    "Stock & Transfers": ("operations.inventory", "operations.site_transfer", "operations.site_transfer_kpi", "operations.stock_count", "reports.inventory",
                          "reports.inventory_reports", "reports.site_transfer_reports"),
    "Salary & Advances": ("finance.salary", "finance.advance", "operations.staff"),
    "Loans": ("finance.loan", "reports.loan_interest"),
    "FD & BG": ("finance.fd_bg", "operations.fd", "operations.bg", "reports.fd_bg_reports"),
    "P2": ("finance.p2", "reports.p2_reports"),
    "PC (Govt Officers)": ("finance.pc",),
    "Audit (CA)": ("finance.audit_book",),
    "Checking": ("workflow.checking", "reports.checking_summary"),
    "Reports & Insights": ("reports.catalog", "reports.detailed_reports", "reports.simple_reports", "reports.financial", "reports.operations", "reports.parties",
                           "reports.party_outstanding", "reports.projects", "reports.site_cost", "reports.site_profit", "reports.bank_book", "reports.export",
                           "operations.ledgers", "operations.market"),
    "Dues & Advance Book": ("reports.dues_advance_book",),
    "Work Programme": ("operations.work_programme", "reports.wp_reports"),
    "Budget": ("operations.budget",),
    "Masters": ("masters.bank", "masters.bill_type", "masters.cost_center", "masters.department", "masters.designation", "masters.equipment", "masters.expense_category",
                "masters.hsn_code", "masters.item", "masters.item_category", "masters.labour_category", "masters.opening_balance", "masters.party", "masters.party_type",
                "masters.payment_type", "masters.project", "masters.rate_contract", "masters.site", "masters.site_party_mapping", "masters.unit", "masters.vehicle",
                "masters.bg_purpose", "masters.site_work"),
    "Company Drive": ("operations.drive", "operations.drive_remove"),
    "Settings & Access": ("admin.user", "admin.employee_tracking", "audit.history", "operations.saved_filters", "operations.support"),
}
# Whoever may add or edit entries of these sections also needs the lists the forms read (party, item, unit, category, site).
OWN_TICK = ("operations.labour_deal",)   # owner rule 1F.5: only its own part tick gives it, never the section-wide tick
ENTRY_SECTIONS = ("Challans", "Bills", "Payments", "Receipts & Income", "Expenses & Daily Kharch", "Stock & Transfers", "P2", "Work Programme")
FORM_LISTS = ("masters.party.view", "masters.item.view", "masters.unit.view", "masters.item_category.view", "masters.site.view", "masters.bank.view",
              "masters.party_type.view", "masters.bill_type.view", "masters.payment_type.view", "masters.expense_category.view", "masters.vehicle.view",
              "operations.suppliers.view", "operations.suppliers_for_item.view", "operations.units_for_item.view", "operations.upload.view", "operations.upload.create")


OWN_DASHBOARD = ("operations.user.view", "operations.user.edit")   # a person's own dashboard widget choice
# Owner rule 2026-11-23: every staff member may SEE the Company Drive (only the folders of their own sites / sections).
# Adding, renaming and removing stay with Role Access.
# A screen crash report (ErrorBoundary) may be sent by any signed-in person, so a broken page is seen in the logs.
EVERYONE = ("operations.drive.view", "operations.client_errors.create")
# Owner rule 2026-11-23: whoever may add a Bill and may see (or add) Challans may convert a Challan into a Bill.
# "convert" sits in no Role Access column, so without this nobody except the Super Admin could ever get it.
CONVERT = "operations.challan.convert"
CONVERT_NEEDS = ("finance.bill.create", {"operations.challan.view", "operations.challan.create"})


PART_LABELS = {
    "reports.dashboard": "Dashboard", "reports.kpi": "KPI cards", "operations.user": "Apna dashboard setting",
    "operations.challan": "Challan entry", "operations.labour_register": "Labour Register (haazri / kaam)", "operations.labour_deal": "Deal aur Subcontract banana / badalna", "operations.trip_register": "Trip Register (gaadi bhaada)", "operations.kiraya_register": "Kiraya Register (istemal)", "operations.fee_register": "Fee Register (consultant fees)", "operations.govt_demand": "Govt Demand (royalty, cess, fees, penalty, EMD)", "finance.bill": "Bill entry", "operations.supplier_settlements": "Supplier settlement",
    "finance.payment": "Payment entry", "finance.receipt": "Govt receipt", "operations.other_income": "Other income", "operations.outstanding": "Outstanding / receivables",
    "finance.expense": "Daily Kharch (expense)", "operations.other_expenses": "Other expenses", "finance.roznamcha": "Wallet / Roznamcha",
    "operations.inventory": "Stock (GRN, consumption, adjustment)", "operations.site_transfer": "Site transfer", "operations.site_transfer_kpi": "Site transfer KPI",
    "operations.stock_count": "Stock count", "finance.salary": "Salary", "finance.advance": "Staff advance", "operations.staff": "Staff list",
    "finance.loan": "Loans", "finance.fd_bg": "FD & BG entry", "masters.bg_purpose": "BG Purposes", "masters.site_work": "Site Works (har site ke kaam)", "operations.fd": "FD", "operations.bg": "BG", "finance.p2": "P2 entry", "finance.pc": "PC entry aur reports",
    "finance.audit_book": "Audit (CA) book",
    "reports.dues_advance_book": "Dues & Advance Book (kisko dena, kisse lena)",
    "workflow.checking": "Checking screen", "operations.ledgers": "Ledgers", "operations.market": "Market rates", "operations.work_programme": "Work Programme",
    "operations.budget": "Budget", "admin.user": "Employees / users", "admin.employee_tracking": "Employee tracking", "audit.history": "Record history",
    "operations.saved_filters": "Saved filters", "operations.support": "Support",
    "operations.drive": "Drive: file daalna, naam badalna (dekhna sabko khula hai; View tick = Drive files Checking me)", "operations.drive_remove": "Drive: file / folder hatana (delete)",
}


def part_label(feature):
    module, name = feature.split(".")
    return PART_LABELS.get(feature) or name.replace("_", " ").capitalize() + (" (report)" if module == "reports" else "")


def _columns(features):
    return {col: sorted(k for k, p in CATALOG.items() if f"{p['module']}.{p['feature']}" in features and p["action"] in actions)
            for col, actions in COLUMNS.items()}


def layout():
    """[{section, columns: {view: [keys], ...}, parts: [{key, label, columns}]}] from the live catalogue; a column with no key cannot be ticked."""
    out = []
    for name, features in SECTIONS.items():
        parts = [{"key": feature, "label": part_label(feature), "columns": _columns((feature,))} for feature in features]
        out.append({"section": name, "columns": _columns(tuple(f for f in features if f not in OWN_TICK)), "parts": [p for p in parts if any(p["columns"].values())],
                    "needs": [k for k in FORM_LISTS if k in CATALOG] if name in ENTRY_SECTIONS else []})
    return out


_ENTRY_KEYS = None


def implied_keys(keys):
    """Dependent permissions travel together: Add/Edit of an entry section brings the lists its forms read; Dashboard brings the person's own widget choice."""
    global _ENTRY_KEYS
    if _ENTRY_KEYS is None:
        _ENTRY_KEYS = {k for row in layout() if row["section"] in ENTRY_SECTIONS for p in [row, *row["parts"]] for col in ("add", "edit") for k in p["columns"][col]}
    have = set(keys)
    out = {k for k in FORM_LISTS if k in CATALOG} if _ENTRY_KEYS & have else set()
    if have & {"reports.dashboard.view", "reports.kpi.view"}:
        out.update(k for k in OWN_DASHBOARD if k in CATALOG)
    out.update(k for k in EVERYONE if k in CATALOG)
    if CONVERT in CATALOG and CONVERT_NEEDS[0] in have and have & CONVERT_NEEDS[1]:
        out.add(CONVERT)
    return out


def ticks(keys):
    """Effective keys -> {section: {column: full | part | none}}."""
    have = set(keys)
    return {row["section"]: {col: ("none" if not ks or not have & set(ks) else "full" if set(ks) <= have else "part") for col, ks in row["columns"].items()}
            for row in layout()}
