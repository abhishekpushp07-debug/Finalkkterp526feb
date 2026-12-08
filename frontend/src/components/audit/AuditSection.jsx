import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronDown, ChevronRight, ExternalLink, Loader2, Search } from 'lucide-react';
import { formatDate } from '../../services/api';
import { StatusChip } from '../pc/pcKit';
import { auditApi, errText, EXTRA_LABELS, rupees } from './auditKit';
import { recentOrder, useRecentFirst } from '../../hooks/useRecentFirst';
import { RecentFirstButton } from '../RecentFirstButton';

const PAGE = 50;
const TH = 'px-3 py-2.5 text-left text-[11px] font-extrabold uppercase tracking-wider text-teal-800';

const cell = (row, [field, , type]) => {
  const value = row[field];
  if (type === 'money') return value === undefined || value === null ? '—' : rupees(value);
  if (type === 'date') return formatDate(value);
  if (field === 'status') return value ? <StatusChip status={value} /> : '—';
  return value || '—';
};

const RowsTable = ({ columns, rows, sectionKey, part, links }) => (
  <table className="w-full min-w-[900px] text-sm" data-testid={`audit-rows-${sectionKey}-${part}`}>
    <thead style={{ background: 'linear-gradient(90deg, rgba(13,148,136,0.08), rgba(13,148,136,0.03))' }}>
      <tr>{columns.map(c => <th key={c[0]} className={`${TH} ${c[2] === 'money' ? 'text-right' : ''}`}>{c[1]}</th>)}<th className={TH} /></tr>
    </thead>
    <tbody>
      {rows.map(r => (
        <tr key={r.id} className="border-b border-slate-100 transition-colors last:border-0 hover:bg-teal-50/40" data-testid={`audit-row-${r.id}`}>
          {columns.map(c => (
            <td key={c[0]} className={`px-3 py-2 ${c[2] === 'money' ? `whitespace-nowrap text-right font-semibold tabular-nums ${r[c[0]] < 0 ? 'text-rose-700' : 'text-slate-900'}` : c[2] === 'date' ? 'whitespace-nowrap text-slate-700' : 'text-slate-700'}`}>{cell(r, c)}</td>
          ))}
          <td className="px-3 py-2 text-right">
            {links && r.link && <Link to={r.link} target="_blank" rel="noreferrer" title="Open the entry" data-testid={`audit-row-open-${r.id}`} className="inline-flex text-teal-700 hover:text-teal-900"><ExternalLink className="h-4 w-4" /></Link>}
          </td>
        </tr>
      ))}
      {!rows.length && <tr><td colSpan={columns.length + 1} className="px-4 py-8 text-center text-slate-500" data-testid={`audit-rows-empty-${sectionKey}`}>No entry matches.</td></tr>}
    </tbody>
  </table>
);

const SectionRows = ({ sectionKey, part, query, api, links }) => {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [find, setFind] = useState('');
  const [shown, setShown] = useState(PAGE);
  const [newest, toggleNewest] = useRecentFirst('audit_book');
  useEffect(() => {
    let live = true;
    setData(null); setError('');
    api.section(sectionKey, { ...query, part }).then(d => live && setData(d)).catch(e => live && setError(errText(e, 'These entries could not be loaded')));
    return () => { live = false; };
  }, [sectionKey, part, query, api]);
  const columns = useMemo(() => {
    if (!data) return [];
    return part === 'out' && !data.columns.some(c => c[0] === 'reason') ? [...data.columns, ['reason', 'Why left out', 'text']] : data.columns;
  }, [data, part]);
  const rows = useMemo(() => {
    if (!data) return [];
    const q = find.trim().toLowerCase();
    const found = q ? data.rows.filter(r => columns.some(c => String(r[c[0]] ?? '').toLowerCase().includes(q))) : data.rows;
    return recentOrder(found, newest, columns.find(c => c[2] === 'date')?.[0]);
  }, [data, find, columns, newest]);
  if (error) return <p className="px-4 py-6 text-sm font-semibold text-red-700" data-testid={`audit-rows-error-${sectionKey}`}>{error}</p>;
  if (!data) return <div className="flex justify-center py-8"><Loader2 className="h-5 w-5 animate-spin text-slate-400" /></div>;
  return (
    <div className="border-t border-slate-100">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-50/70 px-4 py-2.5">
        <label className="relative block w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input value={find} onChange={e => { setFind(e.target.value); setShown(PAGE); }} placeholder="Search in these entries" data-testid={`audit-search-${sectionKey}`}
            className="h-9 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm outline-none transition-colors focus:border-teal-500" />
        </label>
        <div className="flex items-center gap-3">
          <p className="text-xs text-slate-500" data-testid={`audit-rows-count-${sectionKey}`}>{Math.min(shown, rows.length)} of {rows.length} entries</p>
          <RecentFirstButton on={newest} onToggle={() => { toggleNewest(); setShown(PAGE); }} testId={`audit-recent-first-${sectionKey}`} />
        </div>
      </div>
      <div className="overflow-x-auto"><RowsTable columns={columns} rows={rows.slice(0, shown)} sectionKey={sectionKey} part={part} links={links} /></div>
      {rows.length > shown && (
        <div className="border-t border-slate-100 px-4 py-3 text-center">
          <button type="button" onClick={() => setShown(n => n + PAGE * 4)} data-testid={`audit-more-${sectionKey}`}
            className="rounded-full border border-slate-300 bg-white px-4 py-1.5 text-sm font-bold text-slate-700 transition-colors hover:border-teal-500">Show more</button>
        </div>
      )}
    </div>
  );
};

// `api` is where the rows come from (the app, or a CA's secret link); `links` opens an entry in the app.
export const AuditSection = ({ section, part, query, api = auditApi, links = true }) => {
  const [open, setOpen] = useState(false);
  const tally = section[part] || { count: 0, total: 0, by_kind: [] };
  const extras = Object.keys(EXTRA_LABELS).filter(k => tally[k] !== undefined);
  const empty = !tally.count;
  return (
    <section className={`overflow-hidden rounded-2xl border bg-white ${part === 'out' ? 'border-amber-200' : 'border-slate-200'}`} data-testid={`audit-section-${section.key}`}>
      <button type="button" disabled={empty} onClick={() => setOpen(o => !o)} aria-expanded={open} data-testid={`audit-section-toggle-${section.key}`}
        className={`grid w-full grid-cols-[1fr_auto] items-center gap-x-4 px-4 py-3.5 text-left transition-colors ${empty ? 'cursor-default' : 'hover:bg-teal-50/50'}`}>
        <span className="flex min-w-0 items-start gap-2">
          {open ? <ChevronDown className="mt-0.5 h-5 w-5 shrink-0 text-teal-700" /> : <ChevronRight className={`mt-0.5 h-5 w-5 shrink-0 ${empty ? 'text-slate-200' : 'text-slate-400'}`} />}
          <span className="min-w-0">
            <span className="block text-base font-black text-slate-900">{section.title}</span>
            <span className="block text-xs text-slate-500">{section.rule}</span>
          </span>
        </span>
        <span className="text-right">
          <span className={`block text-lg font-black tabular-nums ${empty ? 'text-slate-400' : 'text-slate-900'}`} data-testid={`audit-section-total-${section.key}`}>{rupees(tally.total)}</span>
          <span className="block text-xs text-slate-500" data-testid={`audit-section-count-${section.key}`}>{tally.count} {tally.count === 1 ? 'entry' : 'entries'}</span>
        </span>
      </button>
      {!empty && (tally.by_kind.length > 1 || extras.length > 0) && (
        <div className="flex flex-wrap gap-1.5 px-4 pb-3 pl-11" data-testid={`audit-section-chips-${section.key}`}>
          {extras.map(k => <span key={k} className="rounded-full border border-teal-200 bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold text-teal-800">{EXTRA_LABELS[k]} {rupees(tally[k])}</span>)}
          {tally.by_kind.length > 1 && tally.by_kind.slice(0, 6).map(k => <span key={k.kind} className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">{k.kind} · {k.count} · {rupees(k.total)}</span>)}
        </div>
      )}
      {open && !empty && <SectionRows sectionKey={section.key} part={part} query={query} api={api} links={links} />}
    </section>
  );
};
