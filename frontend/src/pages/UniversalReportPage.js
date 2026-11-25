// Universal Report (Owner and Super Admin): choose what goes in, then read the book on screen or take it as a PDF / Excel.
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { BookOpenCheck, Check, FileDown, FileSpreadsheet, Gem, Link2, Loader2, ShieldAlert } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import { apiError } from '../services/driveApi';
import { EMPTY, bookApi, decodeState, downloadBook, encodeState, ownOrder, prepareBook, sameState } from '../services/universalBook';
import { BookBuilder, SavedViews } from '../components/universal/BookBuilder';
import { BookViewer } from '../components/universal/BookViewer';
import { MonthlyBook } from '../components/universal/MonthlyBook';
import { SERIF } from '../components/universal/BookBlocks';
import { fmt, verdict } from '../components/universal/bookFormat';

const Action = ({ icon: Icon, title, about, tone, busy, ...rest }) => (
  <button type="button" {...rest}
    className={`flex min-w-0 items-center gap-3 rounded-2xl px-4 py-3.5 text-left transition-transform duration-150 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-50 ${tone}`}>
    {busy ? <Loader2 className="h-5 w-5 shrink-0 animate-spin" /> : <Icon className="h-5 w-5 shrink-0" />}
    <span className="min-w-0"><b className="block text-sm">{title}</b><span className="block truncate text-[11px] opacity-80">{about}</span></span>
  </button>
);

const BookLine = ({ job }) => {
  const { words, ok } = verdict(job.meta);
  return (
    <p className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-slate-300" data-testid="ub-book-line">
      <span>{job.meta.scope} · {job.meta.period.text}</span>
      {job.meta.compare && <span>· compared with {job.meta.compare.text}</span>}
      {words && <span className={`flex items-center gap-1 font-bold ${ok ? 'text-emerald-300' : 'text-amber-300'}`} data-testid="ub-book-verdict">· {words}{ok && <Check className="h-3.5 w-3.5" />}</span>}
      <span>· {job.meta.ref} · prepared {job.meta.generated_at}</span>
      {!job.meta.stable && <span className="font-bold text-amber-300">· entries were being saved meanwhile; prepare again for a settled copy</span>}
    </p>
  );
};

const NO_USUAL = { order: [], saved_by: '', saved_at: '' };

function UniversalReport() {
  const [params] = useSearchParams();
  const [options, setOptions] = useState(null);
  const [state, setState] = useState(null);
  const [views, setViews] = useState([]);
  const [usual, setUsual] = useState(NO_USUAL);
  const [size, setSize] = useState(null);
  const [job, setJob] = useState(null);
  const [busy, setBusy] = useState('');
  const [step, setStep] = useState('');
  const [error, setError] = useState('');
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);

  const keys = useMemo(() => (options ? options.chapters.map(c => c.key) : []), [options]);
  // The screen keeps the ticked chapters by name; the server reads "no list" as every chapter.
  const fromServer = useCallback(saved => ({ ...EMPTY, ...saved, sections: saved.sections?.length ? saved.sections : keys }), [keys]);
  // A book with no order of its own is asked for in the company's saved usual order, so the kept book remembers the order it was made in.
  const request = useMemo(() => (state ? { ...state, sections: state.sections.length === keys.length ? [] : state.sections, order: state.order.length ? state.order : usual.order } : null),
    [state, keys, usual]);

  useEffect(() => {
    bookApi.options().then((data) => {
      const all = data.chapters.map(c => c.key), shared = params.get('v') && decodeState(params.get('v'));
      setOptions(data);
      setViews(data.views);
      setUsual(data.usual_order || NO_USUAL);
      setState({ ...EMPTY, ...(shared || {}), sections: shared?.sections?.length ? shared.sections : all });
      if (params.get('book')) openKept(params.get('book'), all);
    }).catch(e => setError(apiError(e, 'Universal Report could not be opened')));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!request) return undefined;
    let live = true;
    const timer = setTimeout(() => bookApi.estimate(request).then(data => live && setSize({ ...data, error: '' }))
      .catch(e => live && setSize({ error: apiError(e, 'These choices cannot make a book') })), 450);
    return () => { live = false; clearTimeout(timer); };
  }, [request]);

  // A book that is already kept (the monthly book, or the link in its mail): shown as it was prepared, with its own choices.
  const openKept = (id, all = keys) => run('screen', async () => {
    const book = await bookApi.job(id);
    if (book.status !== 'done') throw new Error('This book is not ready. Prepare it again.');
    setState({ ...EMPTY, ...book.state, sections: book.state.sections?.length ? book.state.sections : all });
    setJob(book);
    setTimeout(() => document.querySelector('[data-testid="ub-book"]')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 60);
  });
  const patch = useCallback(change => setState(now => ({ ...now, ...change })), []);
  const none = !!state && state.sections.length === 0;

  const run = async (kind, work) => {
    setBusy(kind);
    setError('');
    try { await work(); } catch (e) { setError(apiError(e, e.message || 'Something went wrong. Please try again.')); } finally { if (alive.current) { setBusy(''); setStep(''); } }
  };
  const prepare = async () => {
    const book = await prepareBook(request, () => alive.current, setStep);
    if (book) setJob(book);
    return book;
  };
  const openOnScreen = () => run('screen', async () => {
    if (await prepare()) setTimeout(() => document.querySelector('[data-testid="ub-book"]')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 60);
  });
  const takeFile = fmt => run(fmt, async () => {
    const book = job && sameState(job.state, request) ? job : await prepare();
    if (!book) return;
    setStep(fmt === 'pdf' ? 'Printing the PDF book' : 'Writing the Excel file');
    const file = await downloadBook(book, fmt, () => alive.current);
    if (file) toast.success(fmt === 'pdf' ? `PDF book ready: ${file.pages} pages` : 'Excel file ready');
  });
  const copyLink = async () => {
    const link = `${window.location.origin}/universal-report?v=${encodeState(request)}`;
    try { await navigator.clipboard.writeText(link); toast.success('Link copied. It opens this view for an Owner or Super Admin.'); } catch { toast.message(link); }
  };
  // The company's usual chapter order: kept for every new book and the automatic monthly book; an empty list removes it.
  // Once kept, this book simply follows it (no order of its own), so the list on screen and the book stay as they are.
  const saveUsual = order => bookApi.saveUsualOrder(order).then((kept) => {
    setUsual(kept);
    patch({ order: [] });
    toast.success(kept.order.length ? 'Saved as your usual order. Every new book and the monthly book will follow it.' : 'Your usual order is removed. New books open in the built-in order.');
  }).catch(e => toast.error(apiError(e, 'The usual order could not be saved')));
  const removeUsual = () => (window.confirm('Remove your usual order? New books and the monthly book will go back to the built-in order.') ? saveUsual([]) : Promise.resolve());
  // A saved view keeps only an order of its own; without one it follows the usual order of the day it is used.
  const saveView = name => bookApi.saveView(name.trim(), { ...request, order: ownOrder(keys, state, usual.order) ? state.order : [] }).then((rows) => { setViews(rows); toast.success(`Saved “${name.trim()}”`); return true; })
    .catch((e) => { toast.error(apiError(e, 'The view could not be saved')); return false; });
  const removeView = (view) => {
    if (!window.confirm(`Remove the saved view “${view.name}”?`)) return;
    bookApi.removeView(view.id).then((rows) => { setViews(rows); toast.success('Removed'); }).catch(e => toast.error(apiError(e, 'The view could not be removed')));
  };

  const stale = job && request && !sameState(job.state, request);
  return (
    <div className="mx-auto max-w-[1200px] space-y-6 pb-10" data-testid="universal-report-page">
      <header className="relative overflow-hidden rounded-3xl bg-[#101B3F] px-6 py-7 text-white shadow-xl md:px-9"
        style={{ backgroundImage: 'linear-gradient(118deg, transparent 30%, rgba(255,255,255,0.045) 30%, rgba(255,255,255,0.045) 46%, transparent 46%, transparent 62%, rgba(255,255,255,0.03) 62%, rgba(255,255,255,0.03) 74%, transparent 74%)' }}>
        <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.2em] text-[#D9B66B]"><Gem className="h-4 w-4 fill-[#6E9CF4] text-[#9CC2FF]" />Universal Report · Owner and Super Admin</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight md:text-4xl" style={SERIF} data-testid="universal-report-title">The whole business, one book.</h1>
        <p className="mt-2 max-w-2xl text-sm text-slate-300">{options?.company ? `${options.company} · ` : ''}Current Status, Company Insights, stock, Work Programme, dues and every party's position. No lists of bills or payments: only where things stand.</p>
        {job && <BookLine job={job} />}
      </header>

      {error && <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="universal-report-error">{error}</p>}
      {!options && !error && <p className="flex items-center gap-2 py-8 text-sm text-slate-500" data-testid="universal-report-loading"><Loader2 className="h-4 w-4 animate-spin" />Opening the builder…</p>}

      {options && state && (
        <section className="space-y-6 rounded-3xl border border-slate-200 bg-white p-4 shadow-sm sm:p-7">
          <BookBuilder options={options} state={state} usual={usual} onPatch={patch} onSaveUsual={saveUsual} onRemoveUsual={removeUsual} />
          <p className="text-xs text-slate-600" data-testid="ub-estimate" aria-live="polite">
            {none ? <b className="text-red-700">Tick at least one chapter.</b>
              : size?.error ? <b className="text-red-700">{size.error}</b>
                : size ? <>Book of about <b>{size.pages} pages</b> · {size.sites} sites · up to {size.parties} parties · {size.items} stock items · {fmt(size.period.from, 'date')} to {fmt(size.period.to, 'date')}</> : 'Counting the pages…'}
          </p>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Action icon={BookOpenCheck} title="Open on screen" about={busy === 'screen' ? step || 'Starting…' : 'Read the book here, chapter by chapter'} tone="bg-[#101B3F] text-white" busy={busy === 'screen'}
              disabled={!!busy || none} onClick={openOnScreen} data-testid="ub-open" />
            <Action icon={FileDown} title="Download PDF book" about={busy === 'pdf' ? step || 'Starting…' : 'Print-ready, every chart and table'} tone="bg-[#F3E9D2] text-[#3B2F12]" busy={busy === 'pdf'}
              disabled={!!busy || none} onClick={() => takeFile('pdf')} data-testid="ub-download-pdf" />
            <Action icon={FileSpreadsheet} title="Download Excel" about={busy === 'xlsx' ? step || 'Starting…' : 'One sheet per chapter, full rupees'} tone="bg-emerald-50 text-emerald-900 ring-1 ring-emerald-200" busy={busy === 'xlsx'}
              disabled={!!busy || none} onClick={() => takeFile('xlsx')} data-testid="ub-download-xlsx" />
            <Action icon={Link2} title="Copy link" about="Opens this very view again" tone="bg-slate-100 text-slate-800" disabled={none} onClick={copyLink} data-testid="ub-copy-link" />
          </div>
          <MonthlyBook monthly={options.monthly} busy={!!busy} onOpen={id => openKept(id)} />
          <SavedViews views={views} busy={!!busy || none} onUse={view => { setState(fromServer(view.state)); toast.success(`Showing “${view.name}”`); }} onRemove={removeView} onSave={saveView} />
        </section>
      )}

      {job && stale && <p className="rounded-2xl bg-amber-50 px-5 py-3 text-sm font-semibold text-amber-900" data-testid="ub-stale">The book below was made with the earlier choices. Press “Open on screen” to make it again with the new ones.</p>}
      {job && <BookViewer key={job.id} job={job} />}
    </div>
  );
}

export default function UniversalReportPage() {
  const { user } = useAuth();
  if (user?.is_owner || user?.is_super_admin) return <UniversalReport />;
  return (
    <div className="mx-auto mt-10 flex max-w-md flex-col items-center gap-3 rounded-3xl border border-slate-200 bg-white px-6 py-10 text-center" data-testid="universal-report-denied">
      <ShieldAlert className="h-8 w-8 text-slate-400" />
      <p className="text-lg font-bold text-slate-900">Only for the Owner and Super Admin</p>
      <p className="text-sm text-slate-600">Universal Report shows the whole company in one book, so it is kept for the Owner and Super Admin.</p>
    </div>
  );
}
