// The whole screen a CA gets (own sign-in or secret link): read-only, inside the period and sites the Owner shared.
import React, { useMemo, useState } from 'react';
import { ArrowRightLeft, BookOpenCheck, Gem, ListChecks, Lock, LogOut } from 'lucide-react';
import { MultiSelectDropdown } from '../MultiSelectDropdown';
import { fmt } from '../universal/bookFormat';
import { SERIF } from '../universal/BookBlocks';
import { quartersIn } from './caApi';
import { BAND, MasterBook } from './MasterBook';
import { EntriesBook } from './EntriesBook';
import { TallyPanel } from './TallyPanel';
import { CaOverdueJama } from './CaOverdueJama';

const VIEWS = [['book', 'CA Master Book', BookOpenCheck], ['entries', 'Entries', ListChecks], ['tally', 'Tally', ArrowRightLeft]];
const CHIP = on => `rounded-full border px-3.5 py-1.5 text-xs font-bold transition-colors ${on ? 'border-[#101B3F] bg-[#101B3F] text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-teal-600'}`;
const DATE = 'h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition-colors focus:border-teal-600';

const TopBar = ({ desk, onExit, exitLabel }) => (
  <header className="bg-[#101B3F] text-white" style={BAND} data-testid="ca-desk-header">
    <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
      <div className="min-w-0">
        <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.2em] text-[#D9B66B]"><Gem className="h-4 w-4 fill-[#6E9CF4] text-[#9CC2FF]" />SitePe · Audit (CA)</p>
        <h1 className="mt-1 break-words text-xl font-bold tracking-tight sm:text-2xl" style={SERIF} data-testid="ca-desk-company">{desk.company}</h1>
      </div>
      <div className="flex items-center gap-3">
        <p className="flex items-center gap-1.5 text-xs text-slate-300" data-testid="ca-desk-reader"><Lock className="h-3.5 w-3.5" />Read-only · {desk.label}</p>
        <button type="button" onClick={onExit} data-testid="ca-desk-exit"
          className="flex items-center gap-1.5 rounded-full border border-white/30 bg-white/10 px-3.5 py-2 text-xs font-bold text-white transition-colors hover:bg-white/20"><LogOut className="h-3.5 w-3.5" />{exitLabel}</button>
      </div>
    </div>
  </header>
);

export const CaDesk = ({ source, desk, onExit, exitLabel }) => {
  const { lens, sites = [] } = desk;
  const canDownload = desk.rights ? Boolean(desk.rights.export) : Boolean(lens.download);
  const [[from, to], setRange] = useState([lens.date_from || '', lens.date_to || '']);
  const [siteIds, setSiteIds] = useState([]);
  const [view, setView] = useState('book');
  const quarters = useMemo(() => quartersIn(lens.date_from, lens.date_to), [lens]);
  const names = useMemo(() => Object.fromEntries(sites.map(s => [s.id, s.name])), [sites]);
  const query = useMemo(() => ({ date_from: from, date_to: to, ...(siteIds.length ? { site_ids: siteIds.join(',') } : {}) }), [from, to, siteIds]);
  const whole = from === lens.date_from && to === lens.date_to;
  const inside = from && to && from <= to && from >= lens.date_from && to <= lens.date_to;
  const siteText = (siteIds.length ? siteIds : lens.site_ids).map(id => names[id]).filter(Boolean).join(', ') || 'All sites';

  return (
    <div className="min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="ca-desk">
      <TopBar desk={desk} onExit={onExit} exitLabel={exitLabel} />
      <main className="mx-auto max-w-[1400px] space-y-5 px-4 py-6 sm:px-6">
        {!lens.date_from ? (
          <p className="rounded-2xl border border-slate-200 bg-white px-5 py-10 text-center text-sm text-slate-600" data-testid="ca-desk-nothing">The Owner has not shared any period with you yet.</p>
        ) : <>
          <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="ca-desk-filters">
            <p className="text-xs text-slate-600" data-testid="ca-desk-shared">
              Shared with you: <b className="text-slate-900">{fmt(lens.date_from, 'date')} to {fmt(lens.date_to, 'date')}</b> · {lens.site_ids.length ? `${lens.site_ids.length} ${lens.site_ids.length === 1 ? 'site' : 'sites'}` : 'all sites'} · {canDownload ? 'view and download' : 'view only'}
              {desk.expires_on && <> · the link works till {fmt(desk.expires_on, 'date')}</>}
            </p>
            <div className="flex flex-wrap items-center gap-2" data-testid="ca-desk-periods">
              <button type="button" onClick={() => setRange([lens.date_from, lens.date_to])} aria-pressed={whole} data-testid="ca-desk-period-full" className={CHIP(whole)}>Full period</button>
              {quarters.length > 1 && quarters.map(q => (
                <button key={q.key} type="button" onClick={() => setRange([q.from, q.to])} aria-pressed={from === q.from && to === q.to} data-testid={`ca-desk-period-${q.key}`} className={CHIP(!whole && from === q.from && to === q.to)}>{q.label}</button>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-2 text-sm font-medium text-slate-600">
              <span>From</span>
              <input type="date" value={from} min={lens.date_from} max={lens.date_to} onChange={e => setRange([e.target.value, to])} data-testid="ca-desk-from" className={DATE} />
              <span>To</span>
              <input type="date" value={to} min={lens.date_from} max={lens.date_to} onChange={e => setRange([from, e.target.value])} data-testid="ca-desk-to" className={DATE} />
              {sites.length > 1 && (
                <div className="w-full sm:ml-2 sm:w-64" data-testid="ca-desk-site-filter">
                  <MultiSelectDropdown options={sites.map(s => ({ value: s.id, label: s.name }))} selected={siteIds} onChange={setSiteIds} placeholder="All shared sites" allLabel="All shared sites" data-testid="ca-desk-sites" />
                </div>
              )}
            </div>
            {!inside && <p className="text-sm font-semibold text-red-700" data-testid="ca-desk-period-error">Choose dates inside the shared period, with From before To.</p>}
          </div>

          <div className="flex flex-wrap gap-2" role="tablist" data-testid="ca-desk-views">
            {VIEWS.map(([key, label, Icon]) => (
              <button key={key} type="button" role="tab" aria-selected={view === key} onClick={() => setView(key)} data-testid={`ca-desk-view-${key}`}
                className={`flex items-center gap-2 rounded-full border px-4 py-2.5 text-sm font-bold transition-colors ${view === key ? 'border-[#101B3F] bg-[#101B3F] text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-teal-600'}`}>
                <Icon className="h-4 w-4" />{label}
              </button>
            ))}
          </div>

          {source.overdueJama && <CaOverdueJama source={source} />}
          {inside && view === 'book' && <MasterBook source={source} query={query} canDownload={canDownload} />}
          {inside && view === 'entries' && <EntriesBook source={source} query={query} canDownload={canDownload} siteText={siteText} />}
          {inside && view === 'tally' && <TallyPanel source={source} query={query} canDownload={canDownload} canEdit={false} />}
        </>}
        <p className="pb-4 text-center text-[11px] text-slate-500" data-testid="ca-desk-foot">Read-only copy from SitePe. Nothing on this screen can change the company's entries.</p>
      </main>
    </div>
  );
};
