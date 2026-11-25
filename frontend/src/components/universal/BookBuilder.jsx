// The builder: every choice that shapes a book. It only changes the choices; the page decides when a book is made.
import React, { useCallback, useMemo, useState } from 'react';
import { ArrowDown, ArrowUp, BookmarkPlus, X } from 'lucide-react';
import { MultiSelectDropdown } from '../MultiSelectDropdown';
import { chapterOrder, ownOrder, quickRanges } from '../../services/universalBook';
import { fmt } from './bookFormat';
import { SiteCardsPick } from './SiteCardsPick';

const FIRST = 150;
const POSITIONS = [{ id: 'DUE', label: 'Due' }, { id: 'ADVANCE', label: 'Advance' }, { id: 'SETTLED', label: 'Settled' }];
const UNITS = [{ key: 'auto', label: 'Auto' }, { key: 'cr', label: '₹ Cr' }, { key: 'lakh', label: '₹ L' }, { key: 'exact', label: 'Exact' }];
const INPUT = 'h-9 w-full rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-800 outline-none focus:border-teal-600';
const CAPTION = 'mb-1 block text-[10px] font-bold uppercase tracking-[0.12em] text-slate-500';
const chip = on => `rounded-full px-3 py-1.5 text-xs font-bold transition-colors ${on ? 'bg-[#101B3F] text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`;

const Field = ({ label, children }) => <div className="min-w-0"><span className={CAPTION}>{label}</span>{children}</div>;

const Chips = ({ items, value, onPick, testId }) => (
  <div className="flex flex-wrap gap-1.5" role="radiogroup">
    {items.map(item => <button key={item.key} type="button" role="radio" aria-checked={value === item.key} onClick={() => onPick(item)} data-testid={`${testId}-${item.key}`} className={chip(value === item.key)}>{item.label}</button>)}
  </div>
);

// A long list shows what is chosen plus its first names; typing searches the whole list.
const Pick = ({ label, all, selected, onPick, allLabel, testId }) => {
  const options = useMemo(() => all.map(one => ({ value: one.id, label: one.label })), [all]);
  const first = useMemo(() => [...options.filter(o => selected.includes(o.value)), ...options.filter(o => !selected.includes(o.value)).slice(0, FIRST)], [options, selected]);
  const search = useCallback(words => Promise.resolve(options.filter(o => o.label.toLowerCase().includes(words.toLowerCase())).slice(0, FIRST)), [options]);
  return (
    <Field label={`${label}${selected.length ? ` · ${selected.length} chosen` : ''}`}>
      <MultiSelectDropdown options={first} selected={selected} onChange={onPick} allLabel={allLabel} placeholder={allLabel} onSearch={options.length > FIRST ? search : undefined} data-testid={testId} />
    </Field>
  );
};

const number = text => (text === '' || Number.isNaN(Number(text)) || Number(text) < 0 ? null : Number(text));

const Filters = ({ options, state, onPatch }) => {
  const typeName = useMemo(() => Object.fromEntries(options.party_types.map(t => [t.id, t.name])), [options]);
  const parties = useMemo(() => options.parties.filter(p => !state.party_types.length || state.party_types.includes(p.type))
    .map(p => ({ id: p.id, label: `${p.name} · ${typeName[p.type] || p.type}` })), [options, state.party_types, typeName]);
  const items = useMemo(() => options.items.filter(i => !state.category_ids.length || state.category_ids.includes(i.category_id))
    .map(i => ({ id: i.id, label: i.unit ? `${i.name} (${i.unit})` : i.name })), [options, state.category_ids]);
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" data-testid="ub-filters">
      <Pick label="Sites" all={options.sites.map(s => ({ id: s.id, label: s.name + (s.inactive ? ' (Inactive)' : '') }))} selected={state.site_ids} allLabel="All sites" testId="ub-filter-sites"
        onPick={site_ids => onPatch({ site_ids, card_site_ids: site_ids.length ? state.card_site_ids.filter(id => site_ids.includes(id)) : state.card_site_ids })} />
      <Pick label="Party types" all={options.party_types.map(t => ({ id: t.id, label: `${t.name} (${t.count})` }))} selected={state.party_types} onPick={party_types => onPatch({ party_types })} allLabel="All party types" testId="ub-filter-party-types" />
      <Pick label="Parties" all={parties} selected={state.party_ids} onPick={party_ids => onPatch({ party_ids })} allLabel="All parties" testId="ub-filter-parties" />
      <Pick label="Position" all={POSITIONS} selected={state.positions} onPick={positions => onPatch({ positions })} allLabel="Due, advance and settled" testId="ub-filter-positions" />
      <Pick label="Item categories" all={options.categories.map(c => ({ id: c.id, label: c.name }))} selected={state.category_ids} onPick={category_ids => onPatch({ category_ids })} allLabel="All categories" testId="ub-filter-categories" />
      <Pick label="Items" all={items} selected={state.item_ids} onPick={item_ids => onPatch({ item_ids })} allLabel="All items" testId="ub-filter-items" />
      <Field label="Due above ₹">
        <input type="number" min="0" inputMode="decimal" value={state.due_above ?? ''} onChange={e => onPatch({ due_above: number(e.target.value) })} placeholder="Any amount" data-testid="ub-filter-due-above" className={INPUT} />
      </Field>
      <Field label="Not paid for (days)">
        <input type="number" min="0" inputMode="numeric" value={state.unpaid_days ?? ''} onChange={e => onPatch({ unpaid_days: number(e.target.value) })} placeholder="Any number of days" data-testid="ub-filter-unpaid-days" className={INPUT} />
      </Field>
      <label className="flex items-center gap-2 self-end pb-2 text-sm text-slate-700">
        <input type="checkbox" checked={state.include_idle} onChange={e => onPatch({ include_idle: e.target.checked })} data-testid="ub-filter-include-idle" className="h-4 w-4 accent-teal-700" />
        Include parties with no entry in the period
      </label>
    </div>
  );
};

const Dates = ({ options, state, onPatch }) => {
  const ranges = useMemo(() => quickRanges(), []);
  const active = ranges.find(r => r.date_from === state.date_from && r.date_to === state.date_to)?.key;
  const day = key => <input type="date" value={state[key] || ''} onChange={e => onPatch({ [key]: e.target.value || null })} data-testid={`ub-${key.replace('_', '-')}`} className={INPUT} />;
  return (
    <div className="space-y-4" data-testid="ub-dates">
      <div className="grid gap-3 sm:grid-cols-[1fr_1fr_2fr]">
        <Field label="From">{day('date_from')}</Field>
        <Field label="To">{day('date_to')}</Field>
        <Field label="Quick range"><Chips items={ranges} value={active} onPick={r => onPatch({ date_from: r.date_from, date_to: r.date_to })} testId="ub-range" /></Field>
      </div>
      <p className="text-[11px] text-slate-500">Empty dates mean this financial year so far ({fmt(options.period.from, 'date')} to {fmt(options.period.to, 'date')}).</p>
      <div className="grid gap-3 sm:grid-cols-[2fr_1fr]">
        <Field label="Compare with"><Chips items={[{ key: 'none', label: 'No comparison' }, ...options.compare.map(c => ({ key: c.key, label: c.label.replace(/^./, s => s.toUpperCase()) }))]}
          value={state.compare} onPick={c => onPatch({ compare: c.key })} testId="ub-compare" /></Field>
        <Field label="Amounts"><Chips items={UNITS} value={state.unit} onPick={u => onPatch({ unit: u.key })} testId="ub-unit" /></Field>
      </div>
      {state.compare === 'custom' && (
        <div className="grid gap-3 sm:grid-cols-[1fr_1fr_2fr]">
          <Field label="Earlier period from">{day('compare_from')}</Field>
          <Field label="Earlier period to">{day('compare_to')}</Field>
        </div>
      )}
    </div>
  );
};

const same = (a, b) => a.length === b.length && a.every(key => b.includes(key));

// "!w-11": the app's phone rule makes every select full width; this one stays a small number badge (it keeps the phone's 44px touch height).
const NUMBER = 'h-8 !w-11 shrink-0 cursor-pointer appearance-none rounded-lg bg-[#101B3F] p-0 text-center text-sm font-bold tabular-nums text-white outline-none transition-colors hover:bg-[#1B2A5C] focus:ring-2 focus:ring-teal-500';
const ARROW = 'flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-900 disabled:opacity-25 disabled:hover:bg-transparent';

const ORDER_CHIP = { usual: 'bg-slate-100 text-slate-600', mine: 'bg-teal-50 text-teal-900 ring-1 ring-teal-200', changed: 'bg-amber-50 text-amber-900 ring-1 ring-amber-200' };
const LINK = 'text-xs font-bold hover:underline disabled:opacity-40';
const savedDay = moment => fmt(new Date(moment).toLocaleDateString('en-CA'), 'date');

// Which chapters go in, and in what order. Order [] = the usual order: the one saved for the company, else Current Status, Company Insights, then the rest.
const Chapters = ({ options, state, usual, onPatch, onSaveUsual, onRemoveUsual }) => {
  const [saving, setSaving] = useState(false);
  const keys = options.chapters.map(c => c.key);
  const byKey = Object.fromEntries(options.chapters.map(c => [c.key, c]));
  const base = chapterOrder(keys, usual.order);
  const full = state.order.length ? chapterOrder(keys, state.order) : base;
  const on = key => state.sections.includes(key);
  const ticked = full.filter(on);
  const saved = usual.order.length > 0, changed = ownOrder(keys, state, usual.order);
  const wait = (work) => { setSaving(true); Promise.resolve(work).finally(() => setSaving(false)); };
  const inKeys = list => keys.filter(key => list.includes(key));
  const toggle = key => onPatch({ sections: inKeys(on(key) ? state.sections.filter(k => k !== key) : [...state.sections, key]) });
  // Puts a chapter at place `to` (1 = first) among the ticked chapters; the others close up around it.
  const place = (key, to) => {
    const rest = full.filter(k => k !== key), others = rest.filter(on);
    const at = others[to - 1] ? rest.indexOf(others[to - 1]) : rest.indexOf(others[others.length - 1]) + 1;
    const next = [...rest.slice(0, at), key, ...rest.slice(at)];
    onPatch({ order: next.filter(on).join() === base.filter(on).join() ? [] : next });
  };
  return (
    <div className="space-y-3" data-testid="ub-chapters-choice">
      <Field label="Ready-made books">
        <Chips items={options.books.map(book => ({ key: book.key, label: book.title, sections: book.sections }))} value={options.books.find(book => same(book.sections, state.sections))?.key}
          onPick={book => onPatch({ sections: inKeys(book.sections) })} testId="ub-book-preset" />
      </Field>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <span className={`${CAPTION} mb-0`}>Chapters · {state.sections.length} of {keys.length}</span>
        <button type="button" onClick={() => onPatch({ sections: keys })} data-testid="ub-chapters-all" className="text-xs font-bold text-teal-700 hover:underline">Select all</button>
        <button type="button" onClick={() => onPatch({ sections: [] })} data-testid="ub-chapters-clear" className="text-xs font-bold text-slate-500 hover:underline">Clear</button>
        <span className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${changed ? ORDER_CHIP.changed : saved ? ORDER_CHIP.mine : ORDER_CHIP.usual}`} data-testid="ub-chapter-order-state">
          {changed ? (saved ? 'Changed for this book' : 'Your own order') : saved ? 'My usual order' : 'Usual order'}
        </span>
        {changed && <button type="button" disabled={saving} onClick={() => wait(onSaveUsual(full))} data-testid="ub-usual-order-save"
          className="rounded-full bg-teal-700 px-3 py-1 text-[11px] font-bold text-white transition-colors hover:bg-teal-800 disabled:opacity-40">Save as my usual order</button>}
        {changed && <button type="button" onClick={() => onPatch({ order: [] })} data-testid="ub-chapters-usual-order" className={`${LINK} text-teal-700`}>{saved ? 'Back to my usual order' : 'Back to the usual order'}</button>}
        {!changed && saved && <button type="button" disabled={saving} onClick={() => wait(onRemoveUsual())} data-testid="ub-usual-order-remove" className={`${LINK} text-slate-500 hover:text-red-700`}>Remove my usual order</button>}
      </div>
      <p className="text-[11px] text-slate-500" data-testid="ub-chapter-order-hint">
        The book runs in these numbers. Pick another number, or use the arrows, to move a chapter earlier or later.{' '}
        {saved
          ? <>This is your usual order{usual.saved_by ? `, saved by ${usual.saved_by}` : ''}{usual.saved_at ? ` on ${savedDay(usual.saved_at)}` : ''}: every new book and the automatic monthly book follow it. To edit it, move the chapters and press “Save as my usual order”.</>
          : <>Left alone, it opens with Current Status, then Company Insights, then the rest. To keep an order of your own for every new book and the automatic monthly book, move the chapters and press “Save as my usual order”.</>}
      </p>
      <div className="gap-x-4 sm:columns-2" data-testid="ub-chapter-order">
        {full.map((key) => {
          const chapter = byKey[key], no = ticked.indexOf(key) + 1;
          return (
            <div key={key} data-testid={`ub-chapter-row-${key}`}
              className={`mb-2 flex break-inside-avoid items-center gap-2 rounded-xl border px-2 py-1.5 transition-colors ${no ? 'border-slate-200 bg-white' : 'border-dashed border-slate-200 bg-slate-50'}`}>
              {no ? (
                <select value={no} onChange={e => place(key, Number(e.target.value))} aria-label={`Place of ${chapter.title} in the book`} data-testid={`ub-chapter-no-${key}`} className={NUMBER} style={{ textAlignLast: 'center' }}>
                  {ticked.map((name, index) => <option key={name} value={index + 1}>{index + 1}</option>)}
                </select>
              ) : <span className="w-11 shrink-0 text-center text-sm font-bold text-slate-300" aria-hidden="true">–</span>}
              <label className="flex min-w-0 flex-1 cursor-pointer items-start gap-2 text-sm text-slate-800">
                <input type="checkbox" checked={state.sections.includes(chapter.key)} onChange={() => toggle(chapter.key)} data-testid={`ub-chapter-check-${chapter.key}`} className="mt-0.5 h-4 w-4 shrink-0 accent-teal-700" />
                <span className="min-w-0"><b className={no ? '' : 'text-slate-500'}>{chapter.title}</b><span className="block text-[11px] leading-snug text-slate-500">{chapter.about}</span></span>
              </label>
              {no > 0 && (
                <span className="flex shrink-0">
                  <button type="button" disabled={no === 1} onClick={() => place(key, no - 1)} aria-label={`Move ${chapter.title} earlier`} data-testid={`ub-chapter-up-${key}`} className={ARROW}><ArrowUp className="h-4 w-4" /></button>
                  <button type="button" disabled={no === ticked.length} onClick={() => place(key, no + 1)} aria-label={`Move ${chapter.title} later`} data-testid={`ub-chapter-down-${key}`} className={ARROW}><ArrowDown className="h-4 w-4" /></button>
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const SavedViews = ({ views, onUse, onRemove, onSave, busy }) => {
  const [name, setName] = useState('');
  const keep = () => onSave(name).then(done => done && setName(''));
  return (
    <div className="space-y-2" data-testid="ub-views">
      <span className={CAPTION}>Saved views</span>
      <div className="flex flex-wrap gap-1.5">
        {views.map(view => (
          <span key={view.id} className="flex items-center rounded-full bg-teal-50 text-xs font-bold text-teal-900 ring-1 ring-teal-200">
            <button type="button" onClick={() => onUse(view)} data-testid={`ub-view-use-${view.id}`} className="rounded-l-full py-1.5 pl-3 pr-1.5 hover:underline">{view.name}</button>
            <button type="button" onClick={() => onRemove(view)} aria-label={`Remove ${view.name}`} data-testid={`ub-view-remove-${view.id}`} className="rounded-r-full py-1.5 pl-1 pr-2.5 text-teal-700 hover:text-red-700"><X className="h-3.5 w-3.5" /></button>
          </span>
        ))}
        {!views.length && <span className="text-xs text-slate-500" data-testid="ub-views-none">Nothing saved yet. Name these choices to use them again in one tap.</span>}
      </div>
      <div className="flex max-w-md gap-2">
        <input value={name} maxLength={60} onChange={e => setName(e.target.value)} placeholder="Name this view to save it" data-testid="ub-view-name" className={INPUT} />
        <button type="button" disabled={busy || !name.trim()} onClick={keep} data-testid="ub-view-save"
          className="flex shrink-0 items-center gap-1.5 rounded-md bg-teal-700 px-3.5 text-xs font-bold text-white transition-colors hover:bg-teal-800 disabled:opacity-40"><BookmarkPlus className="h-4 w-4" />Save view</button>
      </div>
    </div>
  );
};

export const BookBuilder = ({ options, state, usual, onPatch, onSaveUsual, onRemoveUsual }) => (
  <div className="space-y-6" data-testid="ub-builder">
    <Filters options={options} state={state} onPatch={onPatch} />
    <Dates options={options} state={state} onPatch={onPatch} />
    <Chapters options={options} state={state} usual={usual} onPatch={onPatch} onSaveUsual={onSaveUsual} onRemoveUsual={onRemoveUsual} />
    {state.sections.includes('status') && <SiteCardsPick options={options} state={state} onPatch={onPatch} />}
  </div>
);
