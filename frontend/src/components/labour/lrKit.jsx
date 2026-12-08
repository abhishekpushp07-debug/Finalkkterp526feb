import React from 'react';
import axios from '../../services/managedAxios';

const data = promise => promise.then(r => r.data);

export const lrApi = {
  contractors: () => data(axios.get('/api/labour-register/contractors')),
  saveRate: body => data(axios.put('/api/labour-register/rates', body)),
  entries: params => data(axios.get('/api/labour-register/entries', { params })),
  entry: id => data(axios.get(`/api/labour-register/entries/${id}`)),
  save: (body, id) => data(id ? axios.put(`/api/labour-register/entries/${id}`, body) : axios.post('/api/labour-register/entries', body)),
  cancel: (id, reason) => data(axios.post(`/api/labour-register/entries/${id}/cancel`, { reason })),
  month: params => data(axios.get('/api/labour-register/month', { params })),
  bill: body => data(axios.post('/api/labour-register/bill', body)),
  report: params => data(axios.get('/api/labour-register/contractor-report', { params })),
  haazriContacts: () => data(axios.get('/api/labour-register/haazri/contacts')),
  saveHaazriContact: body => data(axios.put('/api/labour-register/haazri/contacts', body)),
  haazriToday: () => data(axios.get('/api/labour-register/haazri/today')),
  haazriSendNow: body => data(axios.post('/api/labour-register/haazri/send-now', body)),
  deals: params => data(axios.get('/api/labour-register/deals', { params })),
  createDeal: body => data(axios.post('/api/labour-register/deals', body)),
  addPart: (dealId, body) => data(axios.post(`/api/labour-register/deals/${dealId}/parts`, body)),
  editPart: (dealId, partId, body) => data(axios.put(`/api/labour-register/deals/${dealId}/parts/${partId}`, body)),
  partStatus: (dealId, partId, body) => data(axios.post(`/api/labour-register/deals/${dealId}/parts/${partId}/status`, body)),
  kistBill: body => data(axios.post('/api/labour-register/kist-bill', body)),
};

export const METHOD_LABEL = { fixed: 'Fixed amount', attendance: 'Haazri par', work: 'Kaam par' };

export const LR = { create: 'operations.labour_register.create', edit: 'operations.labour_register.edit' };
export const errText = (e, fallback) => (typeof e?.response?.data?.detail === 'string' && e.response.data.detail) || fallback;
export const DAY_LABEL = { full: 'Poora din', half: 'Aadha din', overtime: 'Overtime' };
export const fieldClass = 'h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm outline-none transition-colors focus:border-amber-500';

const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 4 });
export const attendanceText = lines => (lines || []).filter(l => l.count).map(l => `${l.item_name} ${qty(l.count)}${l.day_type !== 'full' ? ` (${DAY_LABEL[l.day_type]})` : ''}`).join(', ') || '—';
export const workText = lines => (lines || []).filter(l => l.quantity).map(l => `${l.item_name} ${qty(l.quantity)} ${l.unit}`).join(', ') || '—';

export const StateChips = ({ entry, testId }) => {
  const chips = [];
  if (entry.status === 'cancelled') chips.push(['Cancel', 'bg-rose-100 text-rose-700']);
  else if (entry.bill_id) chips.push([`Bill ${entry.bill_no || 'bana'}`, 'bg-emerald-100 text-emerald-800']);
  else if (entry.fixed_deal) chips.push(['Fixed deal', 'bg-indigo-100 text-indigo-800']);
  else if (entry.sc_record) chips.push(['Record (subcontract)', 'bg-sky-100 text-sky-800']);
  else if (entry.checked_status !== 'rejected') chips.push(['Bill baaki', 'bg-amber-100 text-amber-800']);   // a Rejected entry is never billed
  const check = { checked: ['Checked', 'bg-emerald-50 text-emerald-700'], rejected: ['Rejected', 'bg-rose-50 text-rose-700'], flagged: ['2nd Opinion', 'bg-amber-50 text-amber-800'] }[entry.checked_status]
    || ['Unchecked', 'bg-slate-100 text-slate-600'];
  chips.push(check);
  return (
    <span className="inline-flex flex-wrap gap-1" data-testid={testId}>
      {chips.map(([label, tone]) => <span key={label} className={`whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-bold ${tone}`}>{label}</span>)}
    </span>
  );
};

export const LrShell = ({ title, subtitle, actions, testId, children, eyebrow = 'Contractor · Haazri aur kaam' }) => (
  <div className="-m-4 min-h-screen sm:-m-6" style={{ background: 'linear-gradient(160deg,#fafaf9 0%,#f5f5f4 55%,#fef3c7 140%)' }}>
    <div className="mx-auto max-w-[1400px] space-y-5 px-4 py-6" data-testid={testId}>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] font-extrabold uppercase tracking-[0.18em] text-amber-700">{eyebrow}</p>
          <h1 className="text-2xl font-black text-slate-900 sm:text-3xl">{title}</h1>
          {subtitle && <p className="mt-1 max-w-3xl text-sm text-slate-600">{subtitle}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
      {children}
    </div>
  </div>
);
