import {
  BadgeIndianRupee,
  BookOpen,
  Boxes,
  Building2,
  CalendarRange,
  FileCheck,
  HandCoins,
  Handshake,
  HardHat,
  History,
  IndianRupee,
  Landmark,
  type LucideIcon,
  Package,
  Receipt,
  ShieldCheck,
  Sparkles,
  Users,
  Wallet,
  Zap,
} from "lucide-react-native";

import type { Catalog, Report } from "@/src/pipeline";

export type Story = { key: string; name: string; icon: LucideIcon; ids: string[]; groups: string[] };

export const STORIES: Story[] = [
  { key: "wallet", name: "Wallet", icon: Wallet, ids: ["wallet-ledger", "cash-day-book", "register.roznamcha", "register.daily-kharch"], groups: ["roznamcha-reports"] },
  { key: "p2", name: "P2", icon: Handshake, ids: ["p2.deal-summary", "p2.pending", "p2.commission-cost", "p2.party-statement", "p2.receipts", "register.p2-deals"], groups: [] },
  { key: "labour", name: "Labour Contractor", icon: HardHat, ids: ["subcontract.report", "subcontract.cards", "register.labour"], groups: [] },
  { key: "salary", name: "Salary", icon: BadgeIndianRupee, ids: ["register.salary", "register.salary-payments", "staff-ledger", "salary-tds-pending"], groups: ["salary-reports"] },
  { key: "wp", name: "Work Programme", icon: CalendarRange, ids: ["work-programme"], groups: ["wp-reports"] },
  { key: "pc", name: "PC", icon: FileCheck, ids: ["pc.register", "pc.site-wise", "pc.officer-wise", "pc.summary"], groups: [] },
  { key: "govt", name: "Government", icon: Landmark, ids: ["tds-register", "tax-summary", "register.fd-bg"], groups: ["fd-bg-reports"] },
  {
    key: "stock",
    name: "Stock",
    icon: Boxes,
    ids: ["real-stock-status", "stock-ledger", "register.inventory-transactions", "insights.material-rates", "insights.low-stock", "insights.stock-table", "market-rates", "register.site-transfers"],
    groups: ["inventory-reports", "site-transfer-reports"],
  },
  { key: "expenses", name: "Expenses", icon: Receipt, ids: ["register.other-expenses", "category-kharch", "company-insights.expenses", "site-cost"], groups: ["expense-reports"] },
  {
    key: "ledgers",
    name: "Ledgers",
    icon: BookOpen,
    ids: ["ledger", "total-party-dues", "dues-advance-book", "lender-statements", "register.loans", "company-insights.loans", "company-insights.suppliers", "company-insights.parties", "company-insights.site-suppliers", "company-insights.site-parties"],
    groups: [],
  },
  { key: "employees", name: "Employees", icon: Users, ids: ["employee-tracking", "employee-tracking.team", "employee-tracking.weekly", "employee-tracking.me", "employee-tracking.score"], groups: [] },
  { key: "history", name: "History", icon: History, ids: ["owner-alerts", "global-history", "audit-trail"], groups: [] },
  { key: "quick", name: "Quick & Full", icon: Zap, ids: ["reports-hub"], groups: ["quick-reports", "full-reports"] },
];

export const GRID = [
  { id: "current-status", name: "Company Report", icon: Building2 },
  { id: "company-insights", name: "Current Insights", icon: Sparkles },
  { id: "audit-book", name: "Audit Reports", icon: ShieldCheck },
  { id: "real-stock-status", name: "Real Stock Status", icon: Package },
  { id: "register.payments", name: "All Payments", icon: IndianRupee },
  { id: "loan-interest", name: "All Loans", icon: HandCoins },
];

export const OTHER_BOOKS = ["dues-advance-book", "bank-book", "cash-day-book", "ledger", "loan-interest", "audit-book"];

export const BILL_TABS = [
  { key: "register.bills", label: "Bills" },
  { key: "register.challans", label: "Supplier Challans" },
  { key: "register.kiraya", label: "Kiraya" },
  { key: "register.trip", label: "Trip" },
  { key: "register.fee", label: "Fee" },
  { key: "outstanding.payables", label: "Outstanding Payables" },
];

export const PAYMENT_TABS = [
  { key: "register.payments", label: "Payments" },
  { key: "bank-book", label: "Bank Book" },
  { key: "register.govt-receipts", label: "Govt Receipts" },
  { key: "register.other-income", label: "Other Income" },
  { key: "outstanding.receivables", label: "Outstanding Receivables" },
];

export function reportIndex(catalog: Catalog): Map<string, Report> {
  return new Map(catalog.groups.flatMap((g) => g.reports.filter((r) => r.available).map((r) => [r.id, r] as const)));
}

export function storyReports(story: Story, catalog: Catalog, index: Map<string, Report>): Report[] {
  const fromGroups = catalog.groups.filter((g) => story.groups.includes(g.key)).flatMap((g) => g.reports.filter((r) => r.available && !r.level_of));
  const all = [...story.ids.flatMap((id) => index.get(id) ?? []), ...fromGroups];
  return all.filter((r, i) => all.findIndex((x) => x.id === r.id) === i);
}
