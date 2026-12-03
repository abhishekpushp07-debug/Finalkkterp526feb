import React from 'react';
import { Search } from 'lucide-react';
import { siteLabel } from '../../../../context/SiteContext';
import { MultiSelectDropdown } from '../../../MultiSelectDropdown';
import { BudgetPeriod } from '../../../budget/budgetKit';
import { SORT_LABELS } from './scReportKit';

const Chip = ({ on, onClick, children, testId }) => (
  <button type="button" onClick={onClick} aria-pressed={on} data-testid={testId}
    className={`rounded-full border px-3.5 py-1.5 text-xs font-bold transition-colors duration-150 ${on ? 'border-emerald-700 bg-emerald-700 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-emerald-400'}`}>{children}</button>
);
const Label = ({ children }) => <span className="mb-1 block text-[10px] font-extrabold uppercase tracking-wider text-slate-500">{children}</span>;

// Server filters (period, sites, contractors, kaam, status) reload the report; "dikhao" filters and sort only narrow what is on screen.
export const ScReportFilters = ({ sites, options, from, to, onRange, pick, setPick, view, setView }) => {
  const one = key => value => setPick(p => ({ ...p, [key]: value }));
  const toggle = key => () => setView(v => ({ ...v, [key]: !v[key] }));
  return (
    <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4" data-testid="sc-report-filters">
      <div className="flex flex-wrap items-center gap-3">
        <Chip on={!from} onClick={() => onRange('', to)} testId="sc-report-from-start">Shuru se</Chip>
        <BudgetPeriod from={from} to={to} onChange={onRange} testId="sc-report-period" />
      </div>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div><Label>Site</Label><MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: siteLabel(s) }))} selected={pick.sites} onChange={one('sites')} placeholder="Sab sites" allLabel="Sab sites" data-testid="sc-report-sites" /></div>
        <div><Label>Subcontractor</Label><MultiSelectDropdown options={(options?.parties || []).map(p => ({ value: p.id, label: p.name }))} selected={pick.parties} onChange={one('parties')} placeholder="Sab subcontractor" allLabel="Sab subcontractor" data-testid="sc-report-parties" /></div>
        <div><Label>Work</Label><MultiSelectDropdown options={(options?.works || []).map(w => ({ value: w.id, label: `${w.name} · ${w.site_name}` }))} selected={pick.works} onChange={one('works')} placeholder="Sab works" allLabel="Sab works" data-testid="sc-report-works" /></div>
        <div><Label>Subcontract</Label>
          <div className="flex flex-wrap gap-2">{[['all', 'Sab'], ['active', 'Chalu'], ['closed', 'Band']].map(([k, l]) => <Chip key={k} on={pick.status === k} onClick={() => setPick(p => ({ ...p, status: k }))} testId={`sc-report-status-${k}`}>{l}</Chip>)}</div></div>
      </div>
      <div className="flex flex-wrap items-end gap-3 border-t border-slate-100 pt-3">
        <label className="relative min-w-[220px] flex-1"><Label>Dhoondho</Label>
          <Search className="pointer-events-none absolute bottom-2.5 left-3 h-4 w-4 text-slate-400" />
          <input value={view.q} onChange={e => setView(v => ({ ...v, q: e.target.value }))} placeholder="Subcontractor, Work ya site" data-testid="sc-report-search"
            className="h-9 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm focus:border-emerald-500 focus:outline-none" /></label>
        <div><Label>Sirf dikhao</Label><div className="flex flex-wrap gap-2">
          <Chip on={view.retention} onClick={toggle('retention')} testId="sc-report-only-retention">Retention roka</Chip>
          <Chip on={view.unbilled} onClick={toggle('unbilled')} testId="sc-report-only-unbilled">Bina-bill entries</Chip></div></div>
        <label><Label>Kram</Label>
          <select value={view.sort} onChange={e => setView(v => ({ ...v, sort: e.target.value }))} data-testid="sc-report-sort" className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-sm">
            {Object.entries(SORT_LABELS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
      </div>
    </div>
  );
};
