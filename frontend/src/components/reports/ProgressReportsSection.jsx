import React from 'react';
import { HardHat, Boxes, Users } from 'lucide-react';
import { ReportLinksSection } from './ReportLinksSection';

// Batch14: work programme progress, material vs plan, resources & site activity; each opens its elite view on the owning page.
const wp = id => `/work-programme/reports?open=${id}`;
const pj = n => `/reports/advanced?open=projects/${n}`;
const GROUPS = [
  { id: 'progress', title: 'Progress & Time', icon: HardHat, accent: 'text-violet-700 bg-violet-50 border-violet-200', reports: [
    ['J28', 'Progress Tracking', 'Work done (WP) beside govt billing %', pj(28)],
    ['WPT1', 'Planned vs Achieved', 'Stage × month, cumulative gap in points', wp('T1')],
    ['WPT2', 'Slippage & Critical Stages', 'Who is behind, what is needed per month', wp('T2')],
    ['J34', 'Daily Progress', 'One day: kharcha, income, cash, material', pj(34)],
    ['J35', 'Weekly Summary', 'Seven days + programme at week end', pj(35)],
    ['J36', 'Monthly Review', 'This month vs last month + stages', pj(36)]] },
  { id: 'material', title: 'Material vs Plan', icon: Boxes, accent: 'text-teal-700 bg-teal-50 border-teal-200', reports: [
    ['J30', 'Material vs Budget', 'Target vs WP executed vs stock used', pj(30)],
    ['WPM1', 'Target vs Executed', 'Stage × item with price / qty effect', wp('M1')],
    ['WPM2', 'Material by Stage', 'Item × stage pivot', wp('M2')],
    ['WPM3', 'Monthly Trend vs Target', 'Month target vs actual use', wp('M3')],
    ['WPS1', 'Stock vs Planned Requirement', 'Remaining need vs stock on hand', wp('S1')],
    ['WPS2', 'Next 30/60/90 Day Need', 'Upcoming need vs stock', wp('S2')],
    ['WPS3', 'Stage Availability Risk', 'Shared stock, joint shortage', wp('S3')],
    ['WPS4', 'Monthly Movement vs Plan', 'Item × month target vs use', wp('S4')],
    ['WPS5', 'Excess / Dead Stock', 'Stock beyond the unfinished plan', wp('S5')]] },
  { id: 'resources', title: 'Resources & Contractors', icon: Users, accent: 'text-amber-700 bg-amber-50 border-amber-200', reports: [
    ['J29', 'Resource Utilization', 'Kharcha, paid and due by resource', pj(29)],
    ['J31', 'Labour Analysis', 'Labour contractors: billed, paid, due', pj(31)],
    ['J32', 'Equipment Utilization', 'Charges and assignment history', pj(32)],
    ['J33', 'Subcontractor Performance', 'Billed, paid, retention, due', pj(33)],
    ['SC7', 'Subcontract Report', 'Subcontract-wise kimat, kaam %, bill, retention, baaki + subcontractor paid / balance', '/labour-register/subcontract-report']] },
];

export const ProgressReportsSection = () => <ReportLinksSection prefix="progress" eyebrow="Work Programme & Progress" title="Progress, material and resources"
  note="WP work done ≠ billing · WP executed vs stock used highlighted" groups={GROUPS} />;
