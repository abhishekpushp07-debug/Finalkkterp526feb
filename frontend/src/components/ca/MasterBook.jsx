// The CA Master Book on screen: ten reports in their segments, drawn from the very blocks its PDF and Excel are made of.
import React, { useEffect, useMemo, useState } from 'react';
import { Check, ChevronLeft, ChevronRight, FileDown, FileSpreadsheet, Gem, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Blocks, ChapterTitle, SERIF, datedColumn } from '../universal/BookBlocks';
import { useRecentFirst } from '../../hooks/useRecentFirst';
import { RecentFirstButton } from '../RecentFirstButton';
import { problem } from './caApi';

const PILL = 'flex items-center gap-1 rounded-full border border-slate-300 bg-white px-3.5 py-2 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50 disabled:opacity-40';
export const BAND = { backgroundImage: 'linear-gradient(118deg, transparent 30%, rgba(255,255,255,0.045) 30%, rgba(255,255,255,0.045) 46%, transparent 46%, transparent 62%, rgba(255,255,255,0.03) 62%, rgba(255,255,255,0.03) 74%, transparent 74%)' };
const CHARTS = ['table', 'bars', 'donut', 'columns'];

const FileButton = ({ icon: Icon, label, busy, tone, ...rest }) => (
  <button type="button" {...rest}
    className={`flex items-center gap-2 rounded-full px-4 py-2.5 text-xs font-bold transition-transform duration-150 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-50 ${tone}`}>
    {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Icon className="h-4 w-4" />}{label}
  </button>
);

// [{ name, items }] in book order; a report with only its tiles (nothing happened in the period) is shown lighter.
const segmentsOf = sections => sections.reduce((out, section, index) => {
  const item = { ...section, number: index + 1, quiet: !section.blocks.some(block => CHARTS.includes(block.type)) };
  const last = out[out.length - 1];
  if (last?.name === section.segment) last.items.push(item); else out.push({ name: section.segment, items: [item] });
  return out;
}, []);

const BookHead = ({ meta, canDownload, busy, onFile }) => (
  <header className="relative overflow-hidden rounded-3xl bg-[#101B3F] px-5 py-6 text-white shadow-xl sm:px-8" style={BAND} data-testid="ca-book-head">
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.2em] text-[#D9B66B]"><Gem className="h-4 w-4 fill-[#6E9CF4] text-[#9CC2FF]" />CA Master Book</p>
        <h2 className="mt-2 break-words text-2xl font-bold tracking-tight sm:text-3xl" style={SERIF} data-testid="ca-book-company">{meta.company}</h2>
        <p className="mt-1 text-sm text-slate-300" data-testid="ca-book-period">{meta.period.text} · {meta.scope}</p>
        <p className="mt-1 text-xs text-slate-300" data-testid="ca-book-identity">{meta.address || 'Company GSTIN is not saved yet'}</p>
      </div>
      {canDownload && (
        <div className="flex flex-wrap gap-2" data-access-permission="finance.audit_book.export">
          <FileButton icon={FileDown} label="Download PDF book" busy={busy === 'pdf'} disabled={!!busy} onClick={() => onFile('pdf')} tone="bg-[#F3E9D2] text-[#3B2F12]" data-testid="ca-book-download-pdf" />
          <FileButton icon={FileSpreadsheet} label="Download Excel" busy={busy === 'excel'} disabled={!!busy} onClick={() => onFile('excel')} tone="bg-emerald-50 text-emerald-900" data-testid="ca-book-download-excel" />
        </div>
      )}
    </div>
    <p className="mt-4 flex flex-wrap items-center gap-x-2 gap-y-1 border-t border-white/10 pt-3 text-[11px] text-slate-300" data-testid="ca-book-line">
      <span>Ref {meta.ref} · prepared {meta.generated_at}{meta.generated_by ? ` by ${meta.generated_by}` : ''}</span>
      {meta.bank_matches && <span className="flex items-center gap-1 font-bold text-emerald-300" data-testid="ca-book-bank-tie">· Bank entries match the Bank Book<Check className="h-3.5 w-3.5" /></span>}
    </p>
  </header>
);

const SideNav = ({ segments, active, onGo }) => (
  <nav className="sticky top-4 hidden space-y-4 self-start lg:block" aria-label="Reports" data-testid="ca-book-nav">
    {segments.map(segment => (
      <div key={segment.name}>
        <p className="mb-1.5 px-2 text-[10px] font-bold uppercase tracking-[0.14em] text-[#9A7A32]">{segment.name}</p>
        {segment.items.map(item => (
          <button key={item.key} type="button" onClick={() => onGo(item.key)} aria-current={item.key === active} data-testid={`ca-book-nav-${item.key}`}
            className={`flex w-full items-baseline gap-2 rounded-xl px-3 py-2 text-left text-sm transition-colors ${item.key === active ? 'bg-[#101B3F] font-bold text-white' : `font-semibold hover:bg-slate-100 ${item.quiet ? 'text-slate-400' : 'text-slate-800'}`}`}>
            <span className="w-4 shrink-0 text-[11px] tabular-nums opacity-70">{item.number}</span><span className="min-w-0">{item.title}</span>
          </button>
        ))}
      </div>
    ))}
  </nav>
);

const ChipNav = ({ segments, active, onGo }) => (
  <nav className="-mx-1 flex gap-1.5 overflow-x-auto px-1 pb-2 lg:hidden" aria-label="Reports" data-testid="ca-book-chips">
    {segments.flatMap(segment => segment.items).map(item => (
      <button key={item.key} type="button" onClick={() => onGo(item.key)} aria-current={item.key === active} data-testid={`ca-book-chip-${item.key}`}
        className={`shrink-0 whitespace-nowrap rounded-full px-3.5 py-2 text-xs font-bold transition-colors ${item.key === active ? 'bg-[#101B3F] text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`}>
        {item.number}. {item.title}
      </button>
    ))}
  </nav>
);

export const MasterBook = ({ source, query, canDownload }) => {
  const [state, setState] = useState({ data: null, error: '', loading: true });
  const [active, setActive] = useState('summary');
  const [busy, setBusy] = useState('');
  const [newest, toggleNewest] = useRecentFirst('ca_master_book');

  useEffect(() => {
    let live = true;
    setState(now => ({ ...now, error: '', loading: true }));
    source.reports(query).then(data => live && setState({ data, error: '', loading: false }))
      .catch(async (e) => { const error = await problem(e, 'The CA Master Book could not be opened. Please try again.'); if (live) setState({ data: null, error, loading: false }); });
    return () => { live = false; };
  }, [source, query]);

  const segments = useMemo(() => segmentsOf(state.data?.sections || []), [state.data]);
  const list = useMemo(() => segments.flatMap(segment => segment.items), [segments]);
  const at = Math.max(list.findIndex(item => item.key === active), 0);
  const entry = list[at];
  const go = (key) => { setActive(key); document.querySelector('[data-testid="ca-book-report"]')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
  const takeFile = async (fmt) => {
    setBusy(fmt);
    try { await source.file(fmt, query); toast.success(fmt === 'pdf' ? 'PDF book downloaded' : 'Excel file downloaded'); }
    catch (e) { toast.error(await problem(e, 'The file could not be made. Please try again.')); }
    finally { setBusy(''); }
  };

  if (state.error) return <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="ca-book-error">{state.error}</p>;
  if (!state.data) return <p className="flex items-center gap-2 py-12 text-sm text-slate-500" data-testid="ca-book-loading"><Loader2 className="h-4 w-4 animate-spin" />Preparing the CA Master Book…</p>;
  const { meta } = state.data;
  return (
    <section className={`space-y-5 transition-opacity ${state.loading ? 'opacity-60' : ''}`} data-testid="ca-book">
      <BookHead meta={meta} canDownload={canDownload} busy={busy} onFile={takeFile} />
      <div className="rounded-3xl border border-[#5CC6D6] bg-white p-4 shadow-[0_12px_40px_rgba(16,27,63,0.08)] sm:p-7">
        <ChipNav segments={segments} active={entry.key} onGo={setActive} />
        <div className="grid gap-8 lg:grid-cols-[232px_minmax(0,1fr)]">
          <SideNav segments={segments} active={entry.key} onGo={go} />
          <article className="min-w-0 scroll-mt-4 space-y-5" data-testid="ca-book-report">
            <div>
              <div className="flex items-start justify-between gap-3">
                <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#9A7A32]" data-testid="ca-book-segment">{entry.segment} · report {entry.number} of {list.length}</p>
                {entry.blocks.some(datedColumn) && <RecentFirstButton on={newest} onToggle={toggleNewest} testId="ca-book-recent-first" />}
              </div>
              <div className="mt-1"><ChapterTitle text={entry.title} testId="ca-book-title" /></div>
              <p className="mt-2 text-sm text-slate-600" data-testid="ca-book-tagline">{entry.tagline}</p>
            </div>
            <Blocks key={entry.key} blocks={entry.blocks} unit={meta.unit} prefix={`ca-${entry.key}`} recent={newest} />
            <div className="flex items-center justify-between gap-3 border-t border-slate-200 pt-4">
              <button type="button" disabled={at === 0} onClick={() => go(list[at - 1].key)} data-testid="ca-book-prev" className={PILL}><ChevronLeft className="h-3.5 w-3.5" />Previous report</button>
              <span className="text-xs font-semibold tabular-nums text-slate-500" data-testid="ca-book-position">{at + 1} / {list.length}</span>
              <button type="button" disabled={at === list.length - 1} onClick={() => go(list[at + 1].key)} data-testid="ca-book-next" className={PILL}>Next report<ChevronRight className="h-3.5 w-3.5" /></button>
            </div>
          </article>
        </div>
      </div>
    </section>
  );
};
