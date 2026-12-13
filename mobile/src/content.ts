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
import type { Tone } from "@/src/theme";

/** `tone` tints the story viewer's mesh backdrop and icon. */
export type Story = { key: string; name: string; icon: LucideIcon; tone: Tone; ids: string[]; groups: string[] };

export const STORIES: Story[] = [
  { key: "wallet", name: "Wallet", icon: Wallet, tone: "teal", ids: ["wallet-ledger", "cash-day-book", "register.roznamcha", "register.daily-kharch"], groups: ["roznamcha-reports"] },
  { key: "p2", name: "P2", icon: Handshake, tone: "purple", ids: ["p2.deal-summary", "p2.pending", "p2.commission-cost", "p2.party-statement", "p2.receipts", "register.p2-deals"], groups: [] },
  { key: "labour", name: "Labour Contractor", icon: HardHat, tone: "gold", ids: ["subcontract.report", "subcontract.cards", "register.labour"], groups: [] },
  { key: "salary", name: "Salary", icon: BadgeIndianRupee, tone: "green", ids: ["register.salary", "register.salary-payments", "staff-ledger", "salary-tds-pending"], groups: ["salary-reports"] },
  { key: "wp", name: "Work Programme", icon: CalendarRange, tone: "blue", ids: ["work-programme"], groups: ["wp-reports"] },
  { key: "pc", name: "PC", icon: FileCheck, tone: "navy", ids: ["pc.register", "pc.site-wise", "pc.officer-wise", "pc.summary"], groups: [] },
  { key: "govt", name: "Government", icon: Landmark, tone: "slate", ids: ["tds-register", "tax-summary", "register.fd-bg"], groups: ["fd-bg-reports"] },
  {
    key: "stock",
    name: "Stock",
    icon: Boxes, tone: "teal",
    ids: ["real-stock-status", "stock-ledger", "register.inventory-transactions", "insights.material-rates", "insights.low-stock", "insights.stock-table", "market-rates", "register.site-transfers"],
    groups: ["inventory-reports", "site-transfer-reports"],
  },
  { key: "expenses", name: "Expenses", icon: Receipt, tone: "rose", ids: ["register.other-expenses", "category-kharch", "company-insights.expenses", "site-cost"], groups: ["expense-reports"] },
  {
    key: "ledgers",
    name: "Ledgers",
    icon: BookOpen, tone: "blue",
    ids: ["ledger", "total-party-dues", "dues-advance-book", "lender-statements", "register.loans", "company-insights.loans", "company-insights.suppliers", "company-insights.parties", "company-insights.site-suppliers", "company-insights.site-parties"],
    groups: [],
  },
  { key: "employees", name: "Employees", icon: Users, tone: "purple", ids: ["employee-tracking", "employee-tracking.team", "employee-tracking.weekly", "employee-tracking.me", "employee-tracking.score"], groups: [] },
  { key: "history", name: "History", icon: History, tone: "slate", ids: ["owner-alerts", "global-history", "audit-trail"], groups: [] },
  { key: "quick", name: "Quick & Full", icon: Zap, tone: "gold", ids: ["reports-hub"], groups: ["quick-reports", "full-reports"] },
];

export const GRID = [
  { id: "current-status", name: "Company Report", icon: Building2, tone: "teal" },
  { id: "company-insights", name: "Current Insights", icon: Sparkles, tone: "purple" },
  { id: "audit-book", name: "Audit Reports", icon: ShieldCheck, tone: "green" },
  { id: "real-stock-status", name: "Real Stock Status", icon: Package, tone: "gold" },
  { id: "register.payments", name: "All Payments", icon: IndianRupee, tone: "blue" },
  { id: "loan-interest", name: "All Loans", icon: HandCoins, tone: "rose" },
] satisfies { id: string; name: string; icon: LucideIcon; tone: Tone }[];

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

export type ShownStory = { story: Story; reports: Report[] };

/** The stories row and viewer: decided order, only stories with at least one available report (REQ-34, REQ-35). */
export function shownStories(catalog: Catalog): ShownStory[] {
  const index = reportIndex(catalog);
  return STORIES.map((story) => ({ story, reports: storyReports(story, catalog, index) })).filter((s) => s.reports.length > 0);
}

/** Labels of the shown filters a report cannot open without (not already given by the line's own query). */
export const needsOf = (report: Report | undefined, given: Record<string, unknown> = {}) =>
  (report?.filters ?? []).filter((f) => f.required && !f.hidden && given[f.key] === undefined).map((f) => f.label);
