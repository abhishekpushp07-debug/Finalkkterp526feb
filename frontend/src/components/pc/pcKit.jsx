import React from 'react';
import axios from '../../services/managedAxios';

const data = promise => promise.then(r => r.data);

export const pcApi = {
  officers: params => data(axios.get('/api/pc/officers', { params })),
  saveOfficer: (body, id) => data(id ? axios.put(`/api/pc/officers/${id}`, body) : axios.post('/api/pc/officers', body)),
  entries: params => data(axios.get('/api/pc/entries', { params })),
  entry: id => data(axios.get(`/api/pc/entries/${id}`)),
  saveEntry: (body, id) => data(id ? axios.put(`/api/pc/entries/${id}`, body) : axios.post('/api/pc/entries', body)),
  reverse: (id, body) => data(axios.post(`/api/pc/entries/${id}/reverse`, body)),
  check: (id, body) => data(axios.post(`/api/pc/entries/${id}/check`, body)),
  report: (kind, params, forExport) => data(axios.get(`/api/pc/reports/${kind}${forExport ? '/export' : ''}`, { params })),
};

export const PC = { view: 'finance.pc.view', create: 'finance.pc.create', edit: 'finance.pc.edit', approve: 'finance.pc.approve', export: 'finance.pc.export' };
export const errText = (e, fallback) => (typeof e?.response?.data?.detail === 'string' && e.response.data.detail) || fallback;
export const cashText = flag => (flag ? 'Cash' : 'Cash nahi');

const STATUS = {
  checked: ['Checked', 'border-emerald-200 bg-emerald-50 text-emerald-700'],
  rejected: ['Rejected', 'border-rose-200 bg-rose-50 text-rose-700'],
  flagged: ['2nd Opinion', 'border-amber-200 bg-amber-50 text-amber-800'],
  unchecked: ['Unchecked', 'border-slate-200 bg-slate-50 text-slate-600'],
};
export const statusText = status => (STATUS[status] || STATUS.unchecked)[0];

export const StatusChip = ({ status, testId }) => {
  const [label, tone] = STATUS[status] || STATUS.unchecked;
  return <span data-testid={testId} className={`inline-flex whitespace-nowrap rounded-full border px-2 py-0.5 text-[11px] font-bold ${tone}`}>{label}</span>;
};

export const KindChip = ({ entry }) => {
  if (entry.kind === 'reversal') return <span className="ml-1.5 rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-700">Reverse of {entry.reverses_pc_no}</span>;
  if (entry.kind === 'reversed' || entry.reversal_no) return <span className="ml-1.5 rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-bold text-slate-600">Reverse hui ({entry.reversal_no})</span>;
  return null;
};

export const PcShell = ({ title, subtitle, actions, testId, children }) => (
  <div className="-m-4 min-h-screen sm:-m-6" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 55%,#e7e5e4 100%)' }}>
    <div className="mx-auto max-w-[1400px] space-y-5 px-4 py-6" data-testid={testId}>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] font-extrabold uppercase tracking-[0.18em] text-stone-500">PC · Govt Officers</p>
          <h1 className="text-2xl font-black text-slate-900 sm:text-3xl">{title}</h1>
          {subtitle && <p className="mt-1 text-sm text-slate-600">{subtitle}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
      {children}
    </div>
  </div>
);

export const NoPcRight = () => (
  <p className="rounded-2xl border border-slate-200 bg-white px-5 py-10 text-center text-sm text-slate-600" data-testid="pc-no-right">
    PC ka yeh haq aapke paas nahi hai. Owner se PC ka haq maangiye.
  </p>
);
