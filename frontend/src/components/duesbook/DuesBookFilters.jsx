// One filter panel for the Dues & Advance Book. No tabs: every list opens with search and "Select all", and everything starts selected.
import React from 'react';
import { RotateCcw } from 'lucide-react';
import { MultiSelectDropdown } from '../MultiSelectDropdown';
import PeriodDropdown from '../PeriodDropdown';
import { Droplet } from '../ui/droplet';

const SHOW = [['all', 'Sab'], ['dues', 'Sirf Dues'], ['advance', 'Sirf Advance']];
const SORT = [['amount', 'Badi rakam pehle'], ['name', 'Naam se']];
const LABEL = 'mb-1 block text-[10px] font-bold uppercase tracking-wider text-slate-500';

const Pills = ({ options, value, onPick, testId }) => (
  <div className="lg-drop-host lg-round lg-gel-drop inline-flex flex-wrap gap-1 rounded-full bg-slate-100 p-1 shadow-inner" data-testid={testId}>
    {options.map(([key, label]) => (
      <button key={key} type="button" onClick={() => onPick(key)} aria-pressed={value === key} data-testid={`${testId}-${key}`} data-drop-on={value === key ? 'true' : undefined}
        className={`rounded-full px-3 py-1.5 text-xs font-bold transition-colors ${value === key ? 'text-white' : 'text-slate-700 hover:bg-slate-200'}`}>{label}</button>
    ))}<Droplet active={value} testId={`${testId}-droplet`} />
  </div>
);

export const DuesBookFilters = ({ options, filters, changed, onPatch, onReset }) => {
  const people = options.parties.filter(p => !filters.party_types.length || filters.party_types.includes(p.type));
  // Choosing types shortens the individual list; an individual of an unticked type is dropped from the choice.
  const pickTypes = (party_types) => {
    const kept = options.parties.filter(p => !party_types.length || party_types.includes(p.type)).map(p => p.id);
    onPatch({ party_types, party_ids: filters.party_ids.filter(id => kept.includes(id)) });
  };
  return (
    <section className="space-y-4 rounded-3xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6" data-testid="dues-book-filters">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <span className={LABEL}>Individual type</span>
          <MultiSelectDropdown options={options.party_types.map(t => ({ value: t.id, label: `${t.name} (${t.count})` }))} selected={filters.party_types} onChange={pickTypes}
            placeholder="Sab types" allLabel="Select all · sab types" data-testid="dues-filter-types" />
        </div>
        <div>
          <span className={LABEL}>Individual</span>
          <MultiSelectDropdown options={people.map(p => ({ value: p.id, label: p.name }))} selected={filters.party_ids} onChange={party_ids => onPatch({ party_ids })}
            placeholder="Sab individuals" allLabel={`Select all · ${people.length} individuals`} data-testid="dues-filter-parties" />
        </div>
        <div>
          <span className={LABEL}>Site</span>
          <MultiSelectDropdown options={options.sites.map(s => ({ value: s.id, label: s.inactive ? `${s.name} (inactive)` : s.name }))} selected={filters.site_ids} onChange={site_ids => onPatch({ site_ids })}
            placeholder="Sab sites" allLabel={options.site_limited ? 'Select all · aapki sab sites' : 'Select all · sab sites'} data-testid="dues-filter-sites" />
        </div>
        <div data-testid="dues-filter-period">
          <span className={LABEL}>Tareekh</span>
          <PeriodDropdown value={filters.period} onChange={period => onPatch({ period })} accent="#101B3F" shadow="16,27,63" placeholder="Shuru se aaj tak" />
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
        <div className="flex items-center gap-2"><span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Dikhana</span>
          <Pills options={SHOW} value={filters.show} onPick={show => onPatch({ show })} testId="dues-filter-show" /></div>
        <label className="flex cursor-pointer items-center gap-2 text-sm font-semibold text-slate-800">
          <input type="checkbox" checked={filters.hide_settled} onChange={e => onPatch({ hide_settled: e.target.checked })} data-testid="dues-filter-hide-settled" className="h-4 w-4 accent-[#101B3F]" />Settled chhupao
        </label>
        <div className="flex items-center gap-2"><span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Kram</span>
          <Pills options={SORT} value={filters.sort} onPick={sort => onPatch({ sort })} testId="dues-filter-sort" /></div>
        {changed && (
          <button type="button" onClick={onReset} data-testid="dues-filter-reset"
            className="ml-auto flex items-center gap-1.5 rounded-full border border-slate-300 bg-white px-3.5 py-1.5 text-xs font-bold text-slate-700 transition-colors hover:bg-slate-50">
            <RotateCcw className="h-3.5 w-3.5" />Sab wapas (Select all)
          </button>
        )}
      </div>
    </section>
  );
};
