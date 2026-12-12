"""Guide 5.0: every website screen in one table (App.js routes + the sidebar's menu names), each with its app phase or "website only"."""
import re
from pathlib import Path

FRONT = Path("/app/frontend/src")

# (address prefix, phase) — the first match wins; "W" = website only; "S" = Play Store pack (last build phase)
RULES = [
    ("/signup", "S"), ("/login", "S"), ("/ceo", "W"), ("/ca/", "W"), ("/morning-mail", "W"), ("/client", "W"), ("/portal", "W"),
    ("/alerts", "W"), ("/broadcasts", "W"), ("/companies", "W"), ("/company/", "W"), ("/support", "W"),
    ("/settings/masters", 1), ("/settings/items", 1), ("/settings/parties", 1), ("/settings/projects", 1), ("/settings/sites", 1),
    ("/settings/inactive-sites", 1), ("/settings/banks", 1), ("/settings/opening-balances", 3), ("/settings/designations", 8),
    ("/settings", "W"), ("/admin/audit-logs", 0), ("/admin", "W"), ("/budget", "W"), ("/drive", "W"), ("/audit-trail", 0),
    ("/dashboard", 0), ("/company-report", 0), ("/universal-report", 0), ("/dues-advance-book", 0), ("/ledgers", 0), ("/audit-book", 0),
    ("/outstanding", 0), ("/category-kharch-report", 0), ("/market-rates", 0), ("/insights", 0), ("/owner-alerts", 0), ("/employee-tracking", 0), ("/checking", 0),
    ("/reports/p2", 0), ("/reports/fd-bg", 0), ("/reports", 0), ("/loans/statements", 0), ("/pc/reports", 0), ("/salary/reports", 0),
    ("/labour-register/subcontract-report", 0), ("/work-programme/reports", 0), ("/inventory/ledger", 0), ("/inventory/stock-ledger", 0),
    ("/inventory/reports", 0), ("/roznamcha/ledger", 0), ("/salary/ledger", 0),
    ("/challans", 2), ("/bills", 2), ("/trip-register", 2), ("/kiraya-register", 2), ("/fee-register", 2), ("/inventory", 2),
    ("/site-transfers", 2), ("/market-rates", 2), ("/grn", 2),
    ("/payments", 3), ("/other-income", 3), ("/loans", 3), ("/opening", 3),
    ("/roznamcha", 4), ("/expenses", 4), ("/other-expenses", 4), ("/wallet", 4),
    ("/p2", 5),
    ("/govt-demand", 6), ("/receipts", 6), ("/tax-office", 6), ("/pc", 6), ("/fd", 6), ("/bg", 6),
    ("/labour-register", 7), ("/work-programme", 7), ("/contracts", 7), ("/subcontract", 7),
    ("/salary", 8), ("/advances", 8), ("/staff", 8), ("/", 0),
]
PHASE_NAMES = {0: "App Phase 0 · Gold (reports & books)", 1: "App Phase 1 · Masters", 2: "App Phase 2 · Challan & Bill", 3: "App Phase 3 · Payment",
               4: "App Phase 4 · Wallet", 5: "App Phase 5 · P2", 6: "App Phase 6 · Government", 7: "App Phase 7 · Contract",
               8: "App Phase 8 · Salary", "W": "Website only", "S": "Play Store pack (last build phase)"}
SECTIONS = {"menuItems": "Menu", "insightItems": "Insight", "roznamchaItems": "Roznamcha", "pcItems": "PC", "auditItems": "Audit",
            "duesBookItems": "Dues Book", "fdBgItems": "FD & BG", "settingsItems": "Settings", "wpNavItems": "Work Programme", "p2Items": "P2"}


def phase_of(path):
    for prefix, phase in RULES:
        if path == prefix or path.startswith(prefix.rstrip("/") + "/") or (prefix != "/" and path.startswith(prefix)):
            return phase
    return "W"


def menu_names():
    """address -> 'Section → Label' from the sidebar (components/Layout.js)."""
    text = (FRONT / "components" / "Layout.js").read_text()
    out = {}
    for var, title in SECTIONS.items():
        m = re.search(rf"const {var}\s*=\s*\[(.*?)\];", text, re.S)
        if not m:
            continue
        for path, label in re.findall(r"path:\s*'([^']+)',\s*label:\s*'([^']+)'", m.group(1)):
            out.setdefault(path, f"{title} → {label}")
    for path, label in re.findall(r"path:\s*'([^']+)',\s*\n?\s*label:\s*'([^']+)'", text):
        out.setdefault(path, f"Menu → {label}")
    return out


def screens():
    text = (FRONT / "App.js").read_text()
    names = menu_names()
    rows, seen = [], set()
    for path, element in re.findall(r'<Route path="([^"]*)" element=\{(.*?)\} />', text):
        path = "/" + path.lstrip("/")
        if path in seen or path == "/*":
            continue
        seen.add(path)
        comps = [c for c in re.findall(r"<([A-Z][A-Za-z0-9_]+)", element) if c not in ("PermissionGate", "Navigate", "Suspense")]
        right = re.search(r'permission="([^"]+)"', element)
        phase = phase_of(path)
        rows.append({"path": path, "screen": comps[0] if comps else "", "menu": names.get(path, ""), "right": right.group(1) if right else "",
                     "phase": phase, "phase_name": PHASE_NAMES[phase]})
    return sorted(rows, key=lambda r: (str(r["phase"]) if isinstance(r["phase"], str) else f"{r['phase']:02d}", r["path"]))
