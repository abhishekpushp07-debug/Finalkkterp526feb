// TDS Register filters (FY, quarter, sites) and the summary tiles.
import React from 'react';
import { MultiSelectDropdown } from '../MultiSelectDropdown';
import { inr } from '../reports/reportFormat';
import { QUARTERS } from '../../services/tdsRegister';

const LABEL = 'mb-1 block text-[10px] font-bold uppercase tracking-wider text-slate-500';

export const TdsRegisterFilters = ({ filters, years, sites, onPatch }) => (
  <section className="grid gap-4 rounded-3xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6 lg:grid-cols-[180px_1fr_260px]" data-testid="tds-register-filters">
    <label className="block">
      <span className={LABEL}>Financial year</span>
      <select value={filters.fy} onChange={e => onPatch({ fy: e.target.value })} data-testid="tds-filter-fy"
        className="h-10 w-full rounded-xl border border-slate-200 bg-white px-3 text-sm font-semibold text-slate-800 outline-none focus:border-cyan-600">
        {years.map(fy => <option key={fy} value={fy}>FY {fy}</option>)}
      </select>
    </label>
    <div>
      <span className={LABEL}>Quarter</span>
      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Quarter" data-testid="tds-filter-quarter">
        {QUARTERS.map(([key, label]) => (
          <button key={key} type="button" onClick={() => onPatch({ quarter: key })} aria-pressed={filters.quarter === key} data-testid={`tds-filter-quarter-${key}`}
            className={`rounded-full px-3.5 py-2 text-xs font-bold transition-[background-color,color] duration-150 ${filters.quarter === key
              ? 'bg-[#0B3B4A] text-white' : 'bg-slate-100 text-slate-700 hover:bg-cyan-50 hover:text-cyan-900'}`}>{label}</button>
        ))}
      </div>
    </div>
    <div>
      <span className={LABEL}>Site</span>
      <MultiSelectDropdown options={sites} selected={filters.site_ids} onChange={site_ids => onPatch({ site_ids })}
        placeholder="Sab sites" allLabel="Select all · sab sites" data-testid="tds-filter-sites" />
    </div>
  </section>
);

const Tile = ({ label, value, sub, tone = 'slate', testId }) => (
  <div className={`rounded-2xl border px-4 py-3.5 ${{ cyan: 'border-cyan-200 bg-cyan-50/70', amber: 'border-amber-200 bg-amber-50', slate: 'border-slate-200 bg-white', green: 'border-emerald-200 bg-emerald-50/70' }[tone]}`} data-testid={testId}>
    <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
    <p className="mt-1 text-xl font-bold tabular-nums text-slate-900" data-testid={`${testId}-value`}>{value}</p>
    {sub && <p className="mt-0.5 text-[11px] text-slate-500">{sub}</p>}
  </div>
);

export const TdsTiles = ({ t }) => (
  <div className="grid grid-cols-2 gap-3 lg:grid-cols-5" data-testid="tds-register-tiles">
    <Tile label="Individual TDS cut" value={inr(t.tds)} sub={`Bills ${inr(t.bill_tds)} · Payments ${inr(t.payment_tds)} · Salary ${inr(t.salary_tds)}`} tone="cyan" testId="tds-tile-cut" />
    <Tile label="Individual TDS deposited" value={inr(t.deposited)} sub="Govt me jama, is period me" tone="green" testId="tds-tile-deposited" />
    <Tile label="Individual TDS to deposit" value={inr(t.to_deposit)} sub={t.opening ? `Pehle ka ${inr(t.opening)} bhi shamil` : 'Period ke ant tak'} tone={t.to_deposit > 0 ? 'amber' : 'slate'} testId="tds-tile-to-deposit" />
    <Tile label="Individuals" value={t.individuals} sub={t.pan_missing ? `${t.pan_missing} ka PAN nahi / galat` : 'Sab ka PAN theek'} tone={t.pan_missing ? 'amber' : 'slate'} testId="tds-tile-individuals" />
    <Tile label="Govt TDS" value={inr(t.govt_tds)} sub={`${t.govt_receipts} receipt · gross ${inr(t.govt_gross)}`} testId="tds-tile-govt" />
  </div>
);
