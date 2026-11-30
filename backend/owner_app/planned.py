"""Reports of the owner's list whose pipeline is not built yet. Each line here becomes a full report module; when it is built, its line is removed.
The App Agent guide prints these too, marked "abhi baaki", so the whole report list is visible from the first day."""
from .kit import F

SITES = F("sites", "Sites", "multi", "sites")
DATES = [F("date_from", "From", "date"), F("date_to", "To", "date")]
TYPES = F("party_types", "Individual types", "multi", "party-types")
PARTIES = F("parties", "Individuals", "multi", "parties")


def plan(report_id, group, name, website, source, filters, levels, meaning, intent):
    return {"id": report_id, "group": group, "name": name, "website": website, "source": source, "rights": [], "filters": filters, "levels": levels,
            "meaning": meaning, "intent": intent, "understand": "Pipeline banne par likha jayega.", "errors": "Pipeline banne par likha jayega."}


REPORTS = [
    plan("universal-report", "universal-report", "Universal Report (paanchon books)", "/universal-report", ["/api/universal-report/*"],
         [SITES, TYPES, PARTIES, F("category_ids", "Item categories", "multi", "item-categories"), F("item_ids", "Items", "multi", "items"),
          F("positions", "Due / Advance / Settled", "multi"), F("due_above", "Due above", "number"), F("unpaid_days", "Not paid for N days", "number"), *DATES,
          F("compare", "Comparison", "choice"), F("unit", "Amount unit", "choice"), F("sections", "Chapters", "multi"), F("order", "Chapter order", "multi"),
          F("card_site_ids", "Site cards", "multi", "sites")], ["Book", "Chapter", "Page (site / party / item / head / card)"],
         "Ek hi book me poori company: 14 chapters, 5 tarah ki book (Whole-company, Finance, Site, Stock, Party).", "Mahine ya kisi bhi period ki poori report ek jagah padhna aur PDF bhejna."),
    plan("dues-advance-book", "books", "Dues & Advance Book", "/dues-advance-book", ["/api/dues-advance-book"],
         [TYPES, PARTIES, SITES, *DATES, F("show", "Show", "choice"), F("hide_settled", "Hide settled", "flag"), F("sort", "Sort", "choice")],
         ["Company", "Individual type", "Individual", "Site"], "Har party ka ledger balance: kis ko dena hai, kis ke paas advance hai.", "Dues aur advance ki poori kitaab."),
    plan("bank-book", "books", "Bank Book", "/reports/bank-book", ["/api/source-reports/bank-book"], [F("bank", "Bank account", "one", "bank-accounts"), *DATES],
         ["Bank account", "Entry"], "Ek bank account ki poori kitaab: opening, har aana-jaana, closing.", "Bank ka balance aur har entry dekhna."),
    plan("cash-day-book", "books", "Cash Day Book", "/reports/cash-day-book", ["/api/reports/cash-day-book"], [*DATES, SITES], ["Company", "Site", "Entry"],
         "Roz ka cash: kitna aaya, kitna gaya, wallet ka opening aur closing.", "Cash par roz nazar."),
    plan("loan-interest-book", "books", "Loan & Interest", "/reports/loan-interest", ["/api/source-reports/loan-interest"], [*DATES, F("loan", "Loan", "one")], ["Loan"],
         "Har loan ka principal, period ka interest (bana aur diya), baaki.", "Loan aur byaaj ka hisaab."),
    plan("site-cost-book", "books", "Site Cost", "/reports/site-cost", ["/api/source-reports/site-cost"], [F("site", "Site", "one", "sites"), *DATES], ["Site"],
         "Ek site ki kharid ka kharcha aur closing stock.", "Site ka maal ka kharcha."),
    plan("audit-book", "books", "Audit (CA) book", "/audit-book", ["/api/audit-book", "/api/audit-book/sections/{key}"], [*DATES, SITES], ["Company", "Section", "Entry"],
         "CA ke liye kitaab: GST wale bill, bank se gaya aur aaya paisa, section-wise.", "CA ko dene se pehle khud dekhna."),
    plan("ledger", "ledgers", "Individual ledger (har type)", "/ledgers", ["/api/ledgers/{party_id}"], [F("party", "Individual", "one", "parties"), *DATES, SITES], ["Individual", "Entry"],
         "Ek Individual (Supplier, Contractor, Lender, Staff ya koi bhi type) ka poora khaata.", "Kisi ek party ka poora len-den."),
    plan("lender-statements", "ledgers", "Lender Statements (monthly)", "/loans/statements", ["/api/lender-statements/months", "/api/lender-statements/{month}"],
         [F("month", "Month", "one")], ["Month", "Loan"], "Har mahine ka lender statement.", "Lender ko dene wala mahine ka hisaab."),
    plan("p2", "p2", "P2 reports (5)", "/reports/p2", ["/api/p2-reports/catalog", "/api/p2-reports/*"], [F("parties", "P2 parties", "multi"), *DATES, F("status", "Status", "choice")],
         ["Company", "Deal / receipt"], "P2 ki 5 reports: Deal Summary, Pending, Receipts Register, Commission Cost, Party Statement.", "P2 ka lena-dena."),
    plan("pc", "pc", "PC reports (4)", "/pc/reports", ["/api/pc/reports/{kind}"], [*DATES, SITES, F("officer", "Govt officer", "one")], ["Company", "Site / officer", "Entry"],
         "PC ki 4 reports: Register, Site-wise, Officer-wise, Summary.", "PC ka poora hisaab."),
    plan("tds-register", "govt-money", "TDS Register", "/reports/tds-register", ["/api/reports/tds-register"], [F("fy", "Financial year", "choice"), F("quarter", "Quarter", "choice"), SITES],
         ["Company", "Individual / bill / payment / salary / deposit"], "Individual TDS: bill se, payment se, salary se; kitna jama hua, kitna Govt ko dena baaki.", "TDS ka poora register."),
    plan("salary-tds-pending", "govt-money", "Salary TDS — Govt ko dena baaki", "/reports/tds-register (Salary TDS)", ["/api/salary-tds/pending"], [F("month", "Month", "one")],
         ["Company", "Slip"], "Salary se kata TDS jo abhi Govt ko jama nahi hua.", "Salary TDS jama karne se pehle dekhna."),
    plan("tax-summary", "govt-money", "Tax Summary (GST + TDS)", "/reports/advanced → Tax Summary", ["/api/reports/financial/tax-summary"], [*DATES, SITES], ["Company", "Document / event"],
         "Kharid par GST, TDS kata / jama / baaki, Govt receipt par kata tax.", "Tax ka poora haal."),
    plan("employee-tracking", "employee-tracking", "Employee tracking", "/employee-tracking", ["/api/employee-tracking/*"], [*DATES, F("user", "Staff / user", "one", "users")],
         ["Team", "Employee", "Day"], "Har employee ka samay, haazri, entries, checking aur score.", "Team ka kaam dekhna."),
    plan("global-history", "global-history", "Global history", "/admin/audit-logs", ["/api/global-audit"],
         [F("module", "Module", "one", "modules"), F("actor", "User", "one", "users"), *DATES], ["Company", "Event"], "Kisne, kab, kya badla.", "Har badlaav ka record."),
    plan("checking", "checking", "Checking dashboard (sirf dekhna)", "/checking", ["/api/checking/pending"], [F("module", "Module", "one", "modules"), F("q", "Search", "text")],
         ["Company (ginti)", "Module", "Entry"], "Kitni entries check hona baaki hain, kis type ki.", "Checking ka bojh dekhna. App se Pass / Flag nahi hota."),
]
