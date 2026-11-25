// Site cards of the Current Status chapter: every site's card (nothing picked), or only the cards of the sites picked here.
import React, { useMemo, useState } from 'react';
import { Search } from 'lucide-react';

const SHOWN = 150;
const CAPTION = 'block text-[10px] font-bold uppercase tracking-[0.12em] text-slate-500';
const LINK = 'text-xs font-bold hover:underline disabled:opacity-40 disabled:hover:no-underline';
const ROW = on => `flex cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-sm transition-colors ${on ? 'border-teal-300 bg-teal-50 text-teal-950' : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300'}`;

const stateLine = (picking, picked, total) => {
  if (!picking) return `Every site's card is printed (${total} ${total === 1 ? 'site' : 'sites'}).`;
  if (!picked) return 'No site picked yet, so every site\'s card will be printed.';
  if (picked === total) return `All ${total} sites picked: every site's card is printed.`;
  return `Cards of ${picked} of ${total} sites will be printed. The Grand Total card and the side-by-side tables still cover every site.`;
};

export const SiteCardsPick = ({ options, state, onPatch }) => {
  const [open, setOpen] = useState(false);
  const [words, setWords] = useState('');
  const sites = useMemo(() => options.sites.filter(site => !state.site_ids.length || state.site_ids.includes(site.id)), [options, state.site_ids]);
  const picked = useMemo(() => sites.filter(site => state.card_site_ids.includes(site.id)).map(site => site.id), [sites, state.card_site_ids]);
  const found = useMemo(() => {
    const text = words.trim().toLowerCase();
    return text ? sites.filter(site => site.name.toLowerCase().includes(text)) : sites;
  }, [sites, words]);
  const picking = open || state.card_site_ids.length > 0;
  // Kept in the sites' own order, and never a site that is not in this book.
  const keep = ids => onPatch({ card_site_ids: sites.filter(site => ids.includes(site.id)).map(site => site.id) });
  const toggle = id => keep(picked.includes(id) ? picked.filter(one => one !== id) : [...picked, id]);
  const flip = () => {
    setWords('');
    setOpen(!picking);
    if (picking) onPatch({ card_site_ids: [] });
  };
  return (
    <div className="rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5 sm:p-4" data-testid="ub-site-cards">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <div className="min-w-0">
          <span className={CAPTION}>Site cards in Current Status</span>
          <p className={`mt-1 text-xs ${picking && !picked.length ? 'font-semibold text-amber-800' : 'text-slate-600'}`} data-testid="ub-site-cards-state">{stateLine(picking, picked.length, sites.length)}</p>
        </div>
        <button type="button" role="switch" aria-checked={picking} onClick={flip} data-testid="ub-site-cards-switch" className="flex shrink-0 items-center gap-2.5 text-xs font-bold text-slate-800">
          <span className={`relative h-6 w-11 rounded-full transition-colors duration-200 ${picking ? 'bg-teal-700' : 'bg-slate-300'}`}>
            <span className={`absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform duration-200 ${picking ? 'translate-x-5' : ''}`} />
          </span>
          Only the sites I pick
        </button>
      </div>
      {picking && (
        <div className="mt-3 space-y-2.5 border-t border-slate-200 pt-3" data-testid="ub-site-cards-picker">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
            <label className="relative min-w-0 flex-1 basis-56">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input type="search" value={words} onChange={e => setWords(e.target.value)} placeholder="Search a site" aria-label="Search a site" data-testid="ub-site-cards-search"
                className="h-9 w-full rounded-md border border-slate-300 bg-white pl-9 pr-3 text-sm text-slate-800 outline-none focus:border-teal-600" />
            </label>
            <button type="button" disabled={!found.length} onClick={() => keep([...picked, ...found.map(site => site.id)])} data-testid="ub-site-cards-all" className={`${LINK} text-teal-700`}>
              {words.trim() ? `Select these ${found.length}` : 'Select all'}
            </button>
            <button type="button" disabled={!picked.length} onClick={() => { setOpen(true); onPatch({ card_site_ids: [] }); }} data-testid="ub-site-cards-clear" className={`${LINK} text-slate-500`}>Clear</button>
            <span className="rounded-full bg-[#101B3F] px-2.5 py-1 text-[11px] font-bold tabular-nums text-white" data-testid="ub-site-cards-count">{picked.length} of {sites.length} picked</span>
          </div>
          <div className="grid max-h-64 gap-1.5 overflow-y-auto pr-1 sm:grid-cols-2 lg:grid-cols-3" data-testid="ub-site-cards-list">
            {found.slice(0, SHOWN).map((site) => {
              const on = picked.includes(site.id);
              return (
                <label key={site.id} className={ROW(on)} data-testid={`ub-site-card-row-${site.id}`}>
                  <input type="checkbox" checked={on} onChange={() => toggle(site.id)} data-testid={`ub-site-card-check-${site.id}`} className="h-4 w-4 shrink-0 accent-teal-700" />
                  <span className="min-w-0 truncate">{site.name}</span>
                  {site.inactive && <span className="ml-auto shrink-0 rounded-full bg-slate-200 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wide text-slate-600">Inactive</span>}
                </label>
              );
            })}
          </div>
          {!found.length && <p className="text-xs text-slate-500" data-testid="ub-site-cards-none">No site matches “{words.trim()}”.</p>}
          {found.length > SHOWN && <p className="text-[11px] text-slate-500" data-testid="ub-site-cards-more">Showing the first {SHOWN} of {found.length}. Type a name to find the rest.</p>}
        </div>
      )}
    </div>
  );
};
