import React from 'react';
import { ClipboardCheck, ShieldAlert, UserCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { canVisitPage } from '../../services/pagePolicies';
import { ReportLinksSection } from './ReportLinksSection';
import { ControlDesk } from './ControlDesk';

// Batch15: checking, approvals, exceptions, audit and party / data controls; each opens its elite view on the owning page.
const op = n => `/reports/advanced?open=operations/${n}`;
const pt = n => `/reports/advanced?open=parties/${n}`;
const GROUPS = [
  { id: 'checking', title: 'Checking & Approvals', icon: ClipboardCheck, accent: 'text-rose-700 bg-rose-50 border-rose-200', reports: [
    ['O60', 'Operations Summary', 'Alerts, approvals and exceptions on one page', op(60)],
    ['O51', 'Approval Workflow', 'Everything waiting for a decision, oldest first', op(51)],
    ['O50', 'Checking Status', 'Passed, unchecked, 2nd opinion, rejected + checkers', op(50)],
    ['O55', 'Document Aging', 'How long entries have waited for the checker', op(55)],
    ['Q05', 'Supplier Unchecked List', 'Supplier challans, bills, payments not passed', '/reports?open=suppliers/unchecked'],
    ['L08', 'Checking Summary', 'All history, entry type by entry type', '/reports/old?open=checking-summary']] },
  { id: 'audit', title: 'Exceptions & Audit', icon: ShieldAlert, accent: 'text-amber-700 bg-amber-50 border-amber-200', reports: [
    ['O56', 'Exception Report', 'Late, duplicate, biggest 5%, rejected, reversed, deleted', op(56)],
    ['O52', 'Audit Trail', 'Who changed what and when', op(52)],
    ['O53', 'User Activity', 'Logins, entries and checking per user', op(53)],
    ['O58', 'KPI Dashboard', 'Profit, cash and checking by month and site', op(58)]] },
  { id: 'masters', title: 'Party & Data Controls', icon: UserCheck, accent: 'text-sky-700 bg-sky-50 border-sky-200', reports: [
    ['V45', 'Inactive Parties', 'No entry for 1800+ days, money still open', pt(45)],
    ['V43', 'Credit Analysis', 'What we owe and what they owe us, with risk', pt(43)],
    ['V44', 'New Parties', 'Added in the period and whether in use', pt(44)],
    ['V47', 'Party Compliance', 'GSTIN / PAN / phone / bank check', pt(47)],
    ['O54', 'Data Quality', 'Missing or wrong details, with the rows', op(54)],
    ['O57', 'Compliance Checklist', 'GST / TDS duties and controls to act on', op(57)]] },
];

export const ControlReportsSection = () => {
  const { user } = useAuth();
  return <ReportLinksSection prefix="control" eyebrow="Control & Audit" title="Checking, approvals, exceptions and audit"
    note="red = act now · amber = look today · tap a row to open the entry" groups={GROUPS}>
    {canVisitPage(user, op(60)) && <ControlDesk />}
  </ReportLinksSection>;
};
