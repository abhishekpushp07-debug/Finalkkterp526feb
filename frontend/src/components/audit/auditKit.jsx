import React from 'react';
import axios from '../../services/managedAxios';

const data = promise => promise.then(r => r.data);

export const auditApi = {
  overview: params => data(axios.get('/api/audit-book', { params })),
  section: (key, params) => data(axios.get(`/api/audit-book/sections/${key}`, { params })),
  exportCopy: params => data(axios.get('/api/audit-book/export', { params })),
};

export const AUDIT = { view: 'finance.audit_book.view', export: 'finance.audit_book.export' };
export const errText = (e, fallback) => (typeof e?.response?.data?.detail === 'string' && e.response.data.detail) || fallback;

const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 2 });
export const rupees = value => inr.format(Number(value) || 0);
export const GROUPS = [['documents', 'Bills'], ['paid', 'Money paid'], ['received', 'Money received'], ['left_only', 'Never in Audit']];
export const EXTRA_LABELS = { taxable: 'Before GST', gst: 'GST', principal: 'Principal', interest: 'Interest', base: 'Charge', gross: 'Gross', tds: 'Govt TDS',
  retention: 'Retention', other: 'Other deduction' };

export const AuditShell = ({ actions, children }) => (
  <div className="-m-4 min-h-screen sm:-m-6" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }}>
    <div className="mx-auto max-w-[1400px] space-y-5 px-4 py-6" data-testid="audit-book-page">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] font-extrabold uppercase tracking-[0.18em] text-teal-700">Audit · CA</p>
          <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl">Audit (CA)</h1>
          <p className="mt-1 max-w-3xl text-sm text-slate-600">Only what is shown to the government. This page only reads; it never changes an entry.</p>
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
      {children}
    </div>
  </div>
);

export const NoAuditRight = () => (
  <p className="rounded-2xl border border-slate-200 bg-white px-5 py-10 text-center text-sm text-slate-600" data-testid="audit-no-right">
    You do not have the Audit (CA) right. Ask the Owner for it.
  </p>
);

export const BankSeal = ({ check, leftOut }) => {
  if (!check) return null;
  const ok = check.matches;
  return (
    <div className={`rounded-2xl border px-5 py-4 ${ok ? 'border-emerald-200 bg-emerald-50' : 'border-red-300 bg-red-50'}`} data-testid="audit-bank-seal">
      <p className="text-xs font-bold uppercase tracking-wider text-slate-500">Bank Book check</p>
      <p className={`mt-1 text-lg font-black ${ok ? 'text-emerald-800' : 'text-red-700'}`} data-testid="audit-bank-seal-value">{ok ? 'Matches the Bank Book' : 'Differs from the Bank Book'}</p>
      {leftOut && check.book_net !== undefined && (
        <p className="mt-1 text-xs text-slate-600" data-testid="audit-bank-seal-detail">
          Bank received {rupees(check.received)} − paid {rupees(check.paid)} = {rupees(check.audit_net)}; Bank Book says {rupees(check.book_net)}.
        </p>
      )}
    </div>
  );
};
