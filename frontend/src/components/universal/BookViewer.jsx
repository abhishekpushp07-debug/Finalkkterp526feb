// The book on screen: chapters across the top, the chapter's own blocks, and a searchable list of its pages.
import React, { useEffect, useMemo, useState } from 'react';
import { ArrowLeft, ChevronLeft, ChevronRight, FileText, Loader2, Search } from 'lucide-react';
import { toast } from 'sonner';
import { bookApi, downloadStatement } from '../../services/universalBook';
import { apiError } from '../../services/driveApi';
import { Blocks, ChapterTitle, NamePlate } from './BookBlocks';

const STEP = 60;
const PILL = 'flex items-center gap-1 rounded-full border border-slate-300 bg-white px-3.5 py-2 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50 disabled:opacity-40';
const Wait = ({ text, testId }) => <p className="flex items-center gap-2 py-8 text-sm text-slate-500" data-testid={testId}><Loader2 className="h-4 w-4 animate-spin" />{text}</p>;
const Oops = ({ text, testId }) => <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid={testId}>{text}</p>;

// Loads one thing for the given keys and forgets a late answer.
const useLoaded = (load, keys, fallback) => {
  const [state, setState] = useState({ data: null, error: '' });
  useEffect(() => {
    let live = true;
    setState({ data: null, error: '' });
    load().then(data => live && setState({ data, error: '' })).catch(e => live && setState({ data: null, error: apiError(e, fallback) }));
    return () => { live = false; };
  }, keys); // eslint-disable-line react-hooks/exhaustive-deps
  return state;
};

const PageList = ({ entry, onOpen }) => {
  const [query, setQuery] = useState('');
  const [shown, setShown] = useState(STEP);
  const found = useMemo(() => {
    const words = query.trim().toLowerCase();
    return entry.pages.map((page, index) => ({ ...page, index })).filter(page => `${page.title} ${page.subtitle} ${page.tag}`.toLowerCase().includes(words));
  }, [entry, query]);
  const label = entry.entity_label.toLowerCase();
  return (
    <section className="space-y-3 border-t border-slate-200 pt-5" data-testid="ub-pages">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm font-bold text-slate-900" data-testid="ub-pages-count">{found.length} of {entry.pages.length} {label} pages</p>
        <div className="relative w-full sm:w-72">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input type="search" value={query} onChange={e => { setQuery(e.target.value); setShown(STEP); }} placeholder={`Search a ${label}`} data-testid="ub-pages-search"
            className="h-10 w-full rounded-full border border-slate-300 bg-white pl-9 pr-4 text-sm outline-none focus:border-teal-600" />
        </div>
      </div>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {found.slice(0, shown).map(page => (
          <button key={page.index} type="button" onClick={() => onOpen(page.index)} data-testid={`ub-page-open-${page.index}`}
            className="min-w-0 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-left transition-colors hover:border-teal-500 hover:bg-teal-50/50">
            <span className="flex items-baseline gap-2"><span className="truncate text-sm font-bold text-slate-900">{page.title}</span>
              {page.tag && <span className="shrink-0 text-[9px] font-bold uppercase tracking-wider text-slate-500">{page.tag}</span>}</span>
            <span className="block truncate text-[11px] text-slate-500">{page.subtitle || `Open this ${label} page`}</span>
          </button>
        ))}
      </div>
      {!found.length && <p className="text-sm text-slate-500" data-testid="ub-pages-none">No {label} matches “{query}”.</p>}
      {shown < found.length && <button type="button" onClick={() => setShown(count => count + STEP * 2)} data-testid="ub-pages-more" className={PILL}>Show more ({found.length - shown} left)</button>}
    </section>
  );
};

// A party page can be sent to the party: its statement of account, for the book's own dates and sites.
const Statement = ({ job, partyId }) => {
  const [busy, setBusy] = useState(false);
  const take = async () => {
    setBusy(true);
    try { await downloadStatement(job, partyId); toast.success('Statement ready'); } catch (e) { toast.error(apiError(e, 'The statement could not be made. Please try again.')); } finally { setBusy(false); }
  };
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl bg-slate-50 px-4 py-3" data-testid="ub-page-statement-bar">
      <button type="button" disabled={busy} onClick={take} data-testid="ub-page-statement"
        className="flex items-center gap-1.5 rounded-full bg-[#101B3F] px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-[#1B2A5C] disabled:opacity-50">
        {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileText className="h-3.5 w-3.5" />}Statement of account (PDF)
      </button>
      <span className="text-[11px] text-slate-500">Ready to send to this party: every bill and payment of {job.meta.period.text}, with the position site by site and month by month.</span>
    </div>
  );
};

const PageView = ({ job, entry, index, unit, onGo }) => {
  const jobId = job.id;
  const { data, error } = useLoaded(() => bookApi.page(jobId, entry.key, index), [jobId, entry.key, index], 'This page could not be opened');
  const last = entry.pages.length - 1;
  return (
    <div className="space-y-5" data-testid="ub-page">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button type="button" onClick={() => onGo(null)} data-testid="ub-page-back" className={PILL}><ArrowLeft className="h-3.5 w-3.5" />All {entry.entity_label.toLowerCase()} pages</button>
        <div className="flex items-center gap-2">
          <button type="button" disabled={index === 0} onClick={() => onGo(index - 1)} data-testid="ub-page-prev" aria-label="Previous page" className={PILL}><ChevronLeft className="h-3.5 w-3.5" /></button>
          <span className="text-xs font-semibold tabular-nums text-slate-600" data-testid="ub-page-position">{index + 1} of {entry.pages.length}</span>
          <button type="button" disabled={index === last} onClick={() => onGo(index + 1)} data-testid="ub-page-next" aria-label="Next page" className={PILL}><ChevronRight className="h-3.5 w-3.5" /></button>
        </div>
      </div>
      {error && <Oops text={error} testId="ub-page-error" />}
      {!data && !error && <Wait text="Opening the page…" testId="ub-page-loading" />}
      {data && <NamePlate page={data} testId="ub-page-plate" />}
      {data && entry.key === 'parties' && <Statement job={job} partyId={data.key} />}
      {data && <Blocks blocks={data.blocks} unit={unit} prefix="ub-page" />}
    </div>
  );
};

const Chapter = ({ job, entry, unit }) => {
  const jobId = job.id;
  const [open, setOpen] = useState(null);
  const { data, error } = useLoaded(() => bookApi.section(jobId, entry.key), [jobId, entry.key], 'This chapter could not be opened');
  return (
    <article className="space-y-5" data-testid={`ub-chapter-body-${entry.key}`}>
      <div>
        <ChapterTitle text={entry.title} testId="ub-chapter-title" />
        <p className="mt-2 text-sm text-slate-600">{entry.tagline}</p>
        {entry.used && <p className="mt-0.5 text-[11px] text-slate-500" data-testid="ub-chapter-used">{entry.used}</p>}
      </div>
      {error && <Oops text={error} testId="ub-chapter-error" />}
      {!data && !error && <Wait text="Opening the chapter…" testId="ub-chapter-loading" />}
      {data && open === null && <Blocks blocks={data.blocks} unit={unit} prefix={`ub-${entry.key}`} />}
      {data && open === null && entry.pages.length > 0 && <PageList entry={entry} onOpen={setOpen} />}
      {open !== null && <PageView job={job} entry={entry} index={open} unit={unit} onGo={setOpen} />}
    </article>
  );
};

export const BookViewer = ({ job }) => {
  const [active, setActive] = useState('');
  const { data: outline, error } = useLoaded(() => bookApi.outline(job.id), [job.id], 'The book could not be opened');
  useEffect(() => { if (outline?.length) setActive(outline[0].key); }, [outline]);
  if (error) return <Oops text={error} testId="ub-book-error" />;
  if (!outline) return <Wait text="Opening the book…" testId="ub-book-loading" />;
  const at = Math.max(outline.findIndex(entry => entry.key === active), 0);
  const entry = outline[at];
  const go = (index) => { setActive(outline[index].key); document.querySelector('[data-testid="ub-book"]')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
  return (
    <section className="rounded-3xl border border-[#5CC6D6] bg-white p-4 shadow-[0_12px_40px_rgba(16,27,63,0.08)] sm:p-7" data-testid="ub-book">
      <nav className="-mx-1 mb-6 flex gap-1.5 overflow-x-auto px-1 pb-2" aria-label="Chapters" data-testid="ub-chapters">
        {outline.map((item, index) => (
          <button key={item.key} type="button" onClick={() => setActive(item.key)} aria-current={item.key === entry.key} data-testid={`ub-chapter-${item.key}`}
            className={`shrink-0 whitespace-nowrap rounded-full px-3.5 py-2 text-xs font-bold transition-colors ${item.key === entry.key ? 'bg-[#101B3F] text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`}>
            {index + 1}. {item.title}{item.pages.length > 0 && <span className="ml-1.5 opacity-70">{item.pages.length}</span>}
          </button>
        ))}
      </nav>
      {entry && <Chapter key={entry.key} job={job} entry={entry} unit={job.meta.unit} />}
      <div className="mt-8 flex items-center justify-between gap-3 border-t border-slate-200 pt-4">
        <button type="button" disabled={at === 0} onClick={() => go(at - 1)} data-testid="ub-chapter-prev" className={PILL}><ChevronLeft className="h-3.5 w-3.5" />Previous chapter</button>
        <span className="text-xs font-semibold tabular-nums text-slate-500" data-testid="ub-chapter-position">{at + 1} / {outline.length}</span>
        <button type="button" disabled={at === outline.length - 1} onClick={() => go(at + 1)} data-testid="ub-chapter-next" className={PILL}>Next chapter<ChevronRight className="h-3.5 w-3.5" /></button>
      </div>
    </section>
  );
};
