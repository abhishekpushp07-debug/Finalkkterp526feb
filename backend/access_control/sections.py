"""Section access (Step 7): the 17 main sections of the app as plain ticks over the registered permission keys."""
from .catalog import CATALOG

COLUMNS = {"view": ("view",), "add": ("create",), "edit": ("edit", "delete"), "check": ("approve",), "export": ("export",)}
# section -> features ("module.feature"); the names match Employee Tracking's main sections.
SECTIONS = {
    "Dashboard": ("reports.dashboard", "reports.kpi", "operations.user"),
    "Challans": ("operations.challan", "reports.challan_register"),
    "Bills": ("finance.bill", "reports.bill_register", "operations.supplier_settlements"),
    "Payments": ("finance.payment", "reports.payment_register", "reports.dues_summary"),
    "Receipts & Income": ("finance.receipt", "operations.other_income", "operations.outstanding"),
    "Expenses & Daily Kharch": ("finance.expense", "operations.other_expenses", "finance.roznamcha", "reports.expense_register", "reports.expense_reports", "reports.roznamcha_reports"),
    "Stock & Transfers": ("operations.inventory", "operations.site_transfer", "operations.site_transfer_kpi", "operations.stock_count", "reports.inventory",
                          "reports.inventory_reports", "reports.site_transfer_reports"),
    "Salary & Advances": ("finance.salary", "finance.advance", "operations.staff"),
    "Loans": ("finance.loan", "reports.loan_interest"),
    "FD & BG": ("finance.fd_bg", "operations.fd", "operations.bg", "reports.fd_bg_reports"),
    "P2": ("finance.p2", "reports.p2_reports"),
    "PC (Govt Officers)": ("finance.pc",),
    "Checking": ("workflow.checking", "reports.checking_summary"),
    "Reports & Insights": ("reports.catalog", "reports.detailed_reports", "reports.simple_reports", "reports.financial", "reports.operations", "reports.parties",
                           "reports.party_outstanding", "reports.projects", "reports.site_cost", "reports.site_profit", "reports.bank_book", "reports.export",
                           "operations.ledgers", "operations.market"),
    "Work Programme": ("operations.work_programme", "reports.wp_reports"),
    "Budget": ("operations.budget",),
    "Masters": ("masters.bank", "masters.bill_type", "masters.cost_center", "masters.department", "masters.designation", "masters.equipment", "masters.expense_category",
                "masters.hsn_code", "masters.item", "masters.item_category", "masters.labour_category", "masters.opening_balance", "masters.party", "masters.party_type",
                "masters.payment_type", "masters.project", "masters.rate_contract", "masters.site", "masters.site_party_mapping", "masters.unit", "masters.vehicle"),
    "Settings & Access": ("admin.user", "admin.employee_tracking", "audit.history", "operations.saved_filters", "operations.support"),
}
# Whoever may add or edit entries of these sections also needs the lists the forms read (party, item, unit, category, site).
ENTRY_SECTIONS = ("Challans", "Bills", "Payments", "Receipts & Income", "Expenses & Daily Kharch", "Stock & Transfers", "P2", "Work Programme")
FORM_LISTS = ("masters.party.view", "masters.item.view", "masters.unit.view", "masters.item_category.view", "masters.site.view", "masters.bank.view",
              "masters.party_type.view", "masters.bill_type.view", "masters.payment_type.view", "masters.expense_category.view", "masters.vehicle.view",
              "operations.suppliers.view", "operations.suppliers_for_item.view", "operations.units_for_item.view", "operations.upload.view", "operations.upload.create")


OWN_DASHBOARD = ("operations.user.view", "operations.user.edit")   # a person's own dashboard widget choice


def layout():
    """[{section, columns: {view: [keys], ...}}] from the live catalogue; a column with no key cannot be ticked."""
    out = []
    for name, features in SECTIONS.items():
        columns = {col: sorted(k for k, p in CATALOG.items() if f"{p['module']}.{p['feature']}" in features and p["action"] in actions)
                   for col, actions in COLUMNS.items()}
        out.append({"section": name, "columns": columns, "needs": [k for k in FORM_LISTS if k in CATALOG] if name in ENTRY_SECTIONS else []})
    return out


_ENTRY_KEYS = None


def implied_keys(keys):
    """Dependent permissions travel together: Add/Edit of an entry section brings the lists its forms read; Dashboard brings the person's own widget choice."""
    global _ENTRY_KEYS
    if _ENTRY_KEYS is None:
        _ENTRY_KEYS = {k for row in layout() if row["section"] in ENTRY_SECTIONS for col in ("add", "edit") for k in row["columns"][col]}
    have = set(keys)
    out = {k for k in FORM_LISTS if k in CATALOG} if _ENTRY_KEYS & have else set()
    if have & {"reports.dashboard.view", "reports.kpi.view"}:
        out.update(k for k in OWN_DASHBOARD if k in CATALOG)
    return out


def ticks(keys):
    """Effective keys -> {section: {column: full | part | none}}."""
    have = set(keys)
    return {row["section"]: {col: ("none" if not ks or not have & set(ks) else "full" if set(ks) <= have else "part") for col, ks in row["columns"].items()}
            for row in layout()}
