import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, X } from 'lucide-react';

// Extra words people type for a page (Hinglish + English); matched like the page name itself.
const ALIASES = {
  '/dashboard': 'home ghar start',
  '/challans': 'challan delivery maal aaya',
  '/labour-register': 'labour register haazri attendance mistri petidar contractor kaam work done subcontract subcontractor theka old deals',
  '/trip-register': 'trip register transporter gaadi bhaada truck tractor dumper tanker freight katauti diesel',
  '/kiraya-register': 'kiraya register rent rented hire machine jcb crane shuttering gaadi meter ghanta istemal agreement mahina',
  '/govt-demand': 'govt demand government sarkari royalty labour cess fees license penalty stamp duty emd security challan vibhag',
  '/fee-register': 'fee register fees consultant architect engineer structural survey legal advocate ca auditor designer retainer agreement mahina',
  '/bills': 'bill invoice purchase',
  '/payments': 'payment bhugtan paisa diya',
  '/expenses': 'kharch kharcha expense daily wallet',
  '/receipts': 'receipt govt sarkari income',
  '/site-transfers': 'transfer maal bheja site',
  '/other-income': 'income aamdani',
  '/tax-office': 'tax office income tax tds gst challan refund tax bana itr',
  '/budget': 'budget special expense',
  '/other-expenses': 'kharch expense',
  '/outstanding/payables': 'dena baki due payable',
  '/outstanding/receivables': 'lena baki due receivable',
  '/checking': 'check verify jaanch maker checker',
  '/ledgers': 'ledger khata hisaab party',
  '/reports/expenses': 'kharch report expense',
  '/reports/roznamcha': 'wallet report roznamcha cash',
  '/salary': 'salary tankhwah wages pagar',
  '/loans': 'loan karz emi',
  '/advances': 'advance udhar staff',
  '/employee-tracking': 'samay time tracking employee score monday report',
  '/drive': 'drive file folder document photo pdf excel word kagaz',
  '/owner-alerts': 'alert red checked entry badli email monday report',
  '/universal-report': 'universal report book whole business pdf excel company status insights stock dues party register',
  '/settings/storage': 'storage photo hisaab jagah size supabase',
  '/pc': 'pc govt officer sarkari adhikari',
  '/pc/new': 'pc nayi entry bharo govt officer',
  '/pc/officers': 'pc govt officers list naam adhikari',
  '/pc/reports': 'pc report register site officer summary',
  '/audit-book': 'audit ca chartered accountant gst tds government sarkar tax bank book',
  '/reports/tds-register': 'tds register 26q 26as individual tds govt tds challan pan quarter jama kata',
  '/dues-advance-book': 'dues advance book baaki dena lena udhaar party supplier lender staff outstanding hisaab kisko kitna',
  '/category-kharch-report': 'kharch category report daily kharch wallet spend diesel food',
  '/inventory': 'stock maal inventory godown',
  '/roznamcha/wallets': 'wallet cash rokad spend kharch',
  '/roznamcha/transfer': 'cash transfer wallet bhejo',
  '/roznamcha/expenses': 'wallet spend kharch review check',
  '/settings/masters': 'master kharch category expense category unit vehicle gaadi labour equipment hsn',
  '/settings/parties': 'party supplier vendor contractor thekedar staff',
  '/settings/items': 'item material saman',
  '/settings/banks': 'bank account khata',
  '/settings/users': 'user employee staff login',
  '/settings/sites': 'site project jagah',
  '/settings/backups': 'backup restore data',
  '/admin/access-control': 'access role permission haq',
  '/fd': 'fd fixed deposit',
  '/bg': 'bg bank guarantee',
  '/p2': 'p2 deal',
  '/market-rates': 'rate bhav market',
};

const matchScore = (word, item) => {
  const label = item.label.toLowerCase();
  if (label.startsWith(word)) return 0;
  if (label.split(/[\s&()/-]+/).some(w => w.startsWith(word))) return 1;
  if (label.includes(word)) return 2;
  const extra = `${ALIASES[item.path] || ''} ${item.section}`.toLowerCase();
  if (extra.split(/\s+/).some(w => w.startsWith(word))) return 3;
  return extra.includes(word) ? 4 : -1;
};

export const rankPages = (items, query) => {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return items.map(item => {
    const scores = words.map(w => matchScore(w, item));
    return scores.includes(-1) ? null : { item, score: scores.reduce((a, b) => a + b, 0) };
  }).filter(Boolean).sort((a, b) => a.score - b.score || a.item.label.localeCompare(b.item.label)).slice(0, 12).map(r => r.item);
};

const Label = ({ text, query }) => {
  const word = query.trim().toLowerCase().split(/\s+/)[0] || '';
  const at = word ? text.toLowerCase().indexOf(word) : -1;
  if (at < 0) return <span className="truncate">{text}</span>;
  return <span className="truncate">{text.slice(0, at)}<mark className="rounded bg-teal-100 px-0.5 text-teal-900">{text.slice(at, at + word.length)}</mark>{text.slice(at + word.length)}</span>;
};

// Drawer search: type a few letters, pick a page from the suggestions (only pages this user may open).
export const NavSearch = ({ groups, onPick }) => {
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [query, setQuery] = useState('');
  const [active, setActive] = useState(0);
  const items = useMemo(() => {
    const seen = new Set();
    return groups.flatMap(g => g.items.map(i => ({ ...i, section: g.title }))).filter(i => !seen.has(i.path) && seen.add(i.path));
  }, [groups]);
  const results = useMemo(() => rankPages(items, query), [items, query]);

  useEffect(() => { setActive(0); }, [query]);
  useEffect(() => {
    const onKey = e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); inputRef.current?.focus(); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const open = item => { setQuery(''); onPick?.(); navigate(item.path); };
  const handleKey = e => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setActive(a => Math.min(a + 1, results.length - 1)); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(a => Math.max(a - 1, 0)); }
    else if (e.key === 'Enter' && results[active]) { e.preventDefault(); open(results[active]); }
    else if (e.key === 'Escape') setQuery('');
  };

  return (
    <div className="sidebar-search rail-hide relative shrink-0 px-4 pt-3" data-testid="nav-search">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <input ref={inputRef} value={query} onChange={e => setQuery(e.target.value)} onKeyDown={handleKey}
          placeholder="Page dhoondhiye..." aria-label="Menu me page dhoondhiye" autoComplete="off" role="combobox"
          aria-expanded={Boolean(query.trim())} aria-controls="nav-search-results"
          className="h-10 w-full rounded-xl border border-slate-200 bg-white pl-9 pr-14 text-sm text-slate-800 outline-none transition-[border-color,box-shadow] duration-150 placeholder:text-slate-400 focus:border-teal-400 focus:ring-2 focus:ring-teal-100"
          data-testid="nav-search-input" />
        {query ? (
          <button type="button" onClick={() => { setQuery(''); inputRef.current?.focus(); }} aria-label="Search saaf kijiye"
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-700" data-testid="nav-search-clear">
            <X className="h-4 w-4" />
          </button>
        ) : <kbd className="pointer-events-none absolute right-2 top-1/2 hidden -translate-y-1/2 rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] font-semibold text-slate-400 lg:inline">Ctrl K</kbd>}
      </div>
      {query.trim() && (
        <div id="nav-search-results" role="listbox" className="nav-search-results absolute left-4 right-4 top-full z-50 mt-1 max-h-[60vh] overflow-y-auto rounded-xl border border-slate-200 bg-white p-1 shadow-xl" data-testid="nav-search-results">
          {results.length ? results.map((item, i) => (
            <button key={item.path} type="button" role="option" aria-selected={i === active} onMouseEnter={() => setActive(i)} onClick={() => open(item)}
              className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm transition-colors ${i === active ? 'bg-teal-50 text-teal-900' : 'text-slate-700 hover:bg-slate-50'}`}
              data-testid={`nav-search-result-${item.path.replace(/^\//, '').replace(/\//g, '-')}`}>
              <item.icon className="h-4 w-4 shrink-0 text-slate-400" />
              <Label text={item.label} query={query} />
              <span className="ml-auto shrink-0 text-[10px] font-semibold uppercase tracking-wide text-slate-400">{item.section}</span>
            </button>
          )) : <p className="px-3 py-3 text-xs text-slate-500" data-testid="nav-search-empty">"{query.trim()}" naam ka koi page nahi mila</p>}
        </div>
      )}
    </div>
  );
};
