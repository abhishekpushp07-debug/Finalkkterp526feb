// Columns of the TDS Register tabs. Money columns total; every entry number opens its own entry.
import React from 'react';
import { Link } from 'react-router-dom';
import { inr } from '../reports/reportFormat';
import { formatDate } from '../../services/api';

const money = (key, label) => ({ key, label, total: 'money', render: r => <span className={`tabular-nums ${r[key] < 0 ? 'text-red-700' : ''}`}>{inr(r[key])}</span> });
const text = (key, label, render) => ({ key, label, total: false, ...(render ? { render } : {}) });
const date = { ...text('date', 'Date', r => <span className="whitespace-nowrap">{formatDate(r.date)}</span>) };
const open = (key, testPrefix) => r => <Link to={r.link} className="whitespace-nowrap font-mono text-xs font-semibold text-cyan-800 underline-offset-2 hover:underline" data-testid={`${testPrefix}-${r.id}`}>{r[key]}</Link>;

export const Pan = ({ row }) => (row.pan_status === 'valid'
  ? <span className="font-mono text-xs">{row.pan}</span>
  : row.pan_status === 'not needed' ? <span className="text-[10px] font-semibold text-slate-400" data-testid="tds-pan-not-needed">not needed</span>
  : <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800" data-testid="tds-pan-flag">{row.pan_status === 'invalid' ? `PAN galat: ${row.pan}` : 'PAN missing'}</span>);
const who = text('party', 'Individual', r => <span className="font-semibold text-slate-800">{r.party || '—'}</span>);
const pan = text('pan', 'PAN', r => <Pan row={r} />);

export const INDIVIDUAL_COLS = [
  { ...who, render: r => <span><b className="text-slate-800">{r.party || '—'}</b><span className="block text-[10px] uppercase tracking-wide text-slate-400">{(r.party_type || '').replace(/_/g, ' ')}</span></span> },
  pan, { key: 'entries', label: 'Entries', total: false, render: r => <span className="tabular-nums">{r.entries}</span> }, money('credited', 'Paid / credited'), money('bill_tds', 'From bills'), money('payment_tds', 'From payments'), money('salary_tds', 'From salary'),
  money('tds', 'Individual TDS cut'), money('opening', 'Before this period'), money('deposited', 'Deposited'), money('to_deposit', 'To deposit'),
];

const statusTone = { Deposited: 'bg-emerald-100 text-emerald-800', 'Part deposited': 'bg-amber-100 text-amber-800', 'Not deposited': 'bg-red-100 text-red-800', 'To deposit': 'bg-red-100 text-red-800' };
export const BILL_COLS = [
  date, text('bill_no', 'Bill no', r => <span>{open('bill_no', 'tds-bill-link')(r)}{r.supplier_invoice_no && <span className="block text-[10px] text-slate-400">Inv {r.supplier_invoice_no}</span>}</span>),
  who, pan, text('site', 'Site'), money('bill_amount', 'Bill amount'), money('tds', 'Individual TDS'), money('deposited', 'Deposited'), money('due', 'To deposit'),
  text('challans', 'Challan', r => (r.challans.length ? r.challans.map(c => <span key={`${c.ref}-${c.date}`} className="block whitespace-nowrap font-mono text-[11px]" title={formatDate(c.date)}>{c.ref} · {inr(c.amount)}</span>) : '—')),
  text('status', 'Status', r => <span className={`whitespace-nowrap rounded-full px-2 py-0.5 text-[10px] font-bold ${statusTone[r.status]}`}>{r.status}</span>),
  text('in_audit', 'In Audit', r => (r.in_audit ? 'Yes' : <span className="font-bold text-amber-700">No</span>)),
];

export const DEPOSIT_COLS = [
  date, text('ref', 'Challan / reference', r => <span className="font-mono text-xs">{r.ref}</span>),
  text('bill_no', 'Bill no', r => <span>{open('bill_no', 'tds-deposit-link')(r)}{r.earlier_bill && <span className="block text-[10px] text-slate-400">pehle ka bill</span>}</span>),
  who, text('bank', 'Bank'), money('amount', 'Amount'),
];

export const PAYMENT_COLS = [
  date, text('payment_no', 'Payment no', r => <span>{open('payment_no', 'tds-payment-link')(r)}{r.cancel && <span className="block text-[10px] font-bold text-red-600">{r.cancel}</span>}</span>),
  who, pan, text('kind', 'Kind', r => <span className="text-xs">{r.kind}{r.salary && <span className="block text-[10px] text-amber-700">Salary</span>}</span>),
  money('party_part', 'Paid to party'), money('tds', 'Individual TDS'), money('total', 'Total credited'),
  text('challan', 'Challan', r => <span className="font-mono text-xs">{r.challan}</span>), text('bank', 'Bank'),
];

const challans = r => (r.challans.length ? r.challans.map(c => <span key={`${c.no}-${c.ref}`} className="block whitespace-nowrap font-mono text-[11px]" title={c.no}>{c.ref} · {inr(c.amount)}</span>) : '—');
export const SALARY_COLS = [
  { ...text('month', 'Salary month', r => <span>{open('month_label', 'tds-salary-link')(r)}<span className="block text-[10px] text-slate-400">cut {formatDate(r.date)}</span></span>) },
  { ...who, label: 'Staff', render: r => <span><b className="text-slate-800">{r.party || '—'}</b>{r.designation && <span className="block text-[10px] text-slate-400">{r.designation}</span>}</span> },
  pan, text('site', 'Site'), money('base', 'Base salary'), money('gross', 'Gross'), money('tds', 'Salary TDS'), money('deposited', 'Deposited'), money('due', 'To deposit'),
  text('challans', 'Challan', challans), text('deposit_date', 'Deposit date', r => (r.deposit_date ? <span className="whitespace-nowrap">{formatDate(r.deposit_date)}</span> : '—')),
  text('status', 'Status', r => <span><span className={`whitespace-nowrap rounded-full px-2 py-0.5 text-[10px] font-bold ${statusTone[r.status]}`} data-testid={`tds-salary-status-${r.id}`}>{r.status}</span>
    {r.checking !== 'checked' && r.due > 0 && <span className="mt-1 block text-[10px] font-semibold text-amber-700">Slip Checking me hai</span>}</span>),
];

export const SALARY_DEPOSIT_COLS = [
  date, text('deposit_no', 'Deposit no', r => <span className="whitespace-nowrap font-mono text-xs font-semibold text-slate-800" data-testid={`tds-salary-deposit-${r.id}`}>{r.deposit_no}
    {r.kind === 'Cancel' && <span className="block text-[10px] font-bold text-red-600">Cancel entry</span>}{r.cancelled && <span className="block text-[10px] font-bold text-red-600">Cancelled</span>}</span>),
  text('ref', 'Challan / reference', r => <span className="font-mono text-xs">{r.ref}</span>), text('bank', 'Bank'),
  text('staff', 'Staff', r => <span className="text-xs"><b>{r.staff_count}</b> · {r.staff}</span>), money('amount', 'Amount'),
  text('checking', 'Checking', r => <span className="text-xs capitalize">{r.checking}</span>),
];

export const GOVT_COLS = [
  date, text('ref', 'Receipt no', open('ref', 'tds-govt-link')), text('ra_bill', 'RA bill'), text('site', 'Site'),
  money('gross', 'Gross'), money('tds', 'Govt TDS'), money('net', 'Net received'), text('bank', 'Bank'),
];
