// Dues & Advance Book: one click shows whom we have to pay and who holds our money, type -> individual -> site.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { FileDown, FileSpreadsheet, Gem, Loader2, ShieldAlert } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import { apiError } from '../services/driveApi';
import { canPermission, canVisitPage } from '../services/pagePolicies';
import { EMPTY, duesBookApi, isChanged, takeBookFile } from '../services/duesBook';
import { ScopedControl } from '../components/access/ScopedControl';
import { SERIF } from '../components/universal/BookBlocks';
import { fmt } from '../components/universal/bookFormat';
import { DuesBookFilters } from '../components/duesbook/DuesBookFilters';
import { Basis, Legend, Saar, TypeChapter, people } from '../components/duesbook/DuesBookParts';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

export const periodText = period => (period.whole ? `Shuru se ${fmt(period.to, 'date')} tak` : `${fmt(period.from, 'date')} se ${fmt(period.to, 'date')} tak`);

const FILES = [
  ['pdf', FileDown, 'Download PDF book', 'Cover, Saar, har type ka chapter, har individual ka segment', 'bg-[#F3E9D2] text-[#3B2F12]'],
  ['xlsx', FileSpreadsheet, 'Download Excel', 'Teen sheet: Saar, Individual-wise, Site-wise', 'bg-emerald-50 text-emerald-900 ring-1 ring-emerald-200'],
];

const NoRight = () => (
  <div className="mx-auto mt-10 flex max-w-md flex-col items-center gap-3 rounded-3xl border border-slate-200 bg-white px-6 py-10 text-center" data-testid="dues-book-denied">
    <ShieldAlert className="h-8 w-8 text-slate-400" />
    <p className="text-lg font-bold text-slate-900">Dues &amp; Advance Book ka haq nahi mila</p>
    <p className="text-sm text-slate-600">Owner Role Access me "Dues &amp; Advance Book" par tick de, tab yeh book khulegi.</p>
  </div>
);

export default function DuesBookPage() {
  const { user, company } = useAuth();
  const [options, setOptions] = useState(null);
  const [filters, setFilters] = useState(EMPTY);
  const [book, setBook] = useState(null);
  const [loading, setLoading] = useState(true);
  const [newest, toggleNewest] = useRecentFirst('dues_book');
  const [error, setError] = useState('');
  const [denied, setDenied] = useState(false);
  const fail = useCallback((e, words) => (e.response?.status === 403 ? setDenied(true) : setError(apiError(e, words))), []);

  useEffect(() => { duesBookApi.options().then(setOptions).catch(e => fail(e, 'Filter ki list nahi khul saki')); }, [fail]);
  useEffect(() => {
    let live = true;
    setLoading(true);
    setError('');
    const timer = setTimeout(() => duesBookApi.book(filters).then(data => live && setBook(data)).catch(e => live && fail(e, 'Book nahi khul saki. Dobara koshish karein.'))
      .finally(() => live && setLoading(false)), 200);
    return () => { live = false; clearTimeout(timer); };
  }, [filters, fail]);

  const patch = useCallback(change => setFilters(now => ({ ...now, ...change })), []);
  const [busy, setBusy] = useState('');
  const [step, setStep] = useState('');
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  // One click: the book of the filters on screen, as a PDF book or an Excel file.
  const take = async (kind) => {
    setBusy(kind);
    setStep('');
    try {
      const file = await takeBookFile(kind, filters, () => alive.current, setStep);
      if (file) toast.success(kind === 'pdf' ? `PDF book taiyar: ${file.pages} panne` : 'Excel file taiyar');
    } catch (e) { toast.error(apiError(e, e.message || 'File nahi ban saki. Dobara koshish karein.')); } finally { if (alive.current) { setBusy(''); setStep(''); } }
  };
  if (denied) return <NoRight />;
  const canLedger = canVisitPage(user, '/ledgers');
  return (
    <div className="mx-auto max-w-[1200px] space-y-6 pb-10" data-testid="dues-book-page">
      <header className="relative overflow-hidden rounded-3xl bg-[#101B3F] px-6 py-7 text-white shadow-xl md:px-9"
        style={{ backgroundImage: 'linear-gradient(118deg, transparent 30%, rgba(255,255,255,0.045) 30%, rgba(255,255,255,0.045) 46%, transparent 46%, transparent 62%, rgba(255,255,255,0.03) 62%, rgba(255,255,255,0.03) 74%, transparent 74%)' }}>
        <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.2em] text-[#D9B66B]"><Gem className="h-4 w-4 fill-[#6E9CF4] text-[#9CC2FF]" />Dues &amp; Advance Book</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight md:text-4xl" style={SERIF} data-testid="dues-book-title">Kisko dena hai, kisse lena hai.</h1>
        <div className="mt-3 h-[2px] w-40 rounded-full bg-[#B8944A]" />
        <p className="mt-3 max-w-2xl text-sm text-slate-300">{company?.name ? `${company.name} · ` : ''}Har individual ka hisaab, site-wise. Bill ya payment ki list nahi: sirf yeh ki hisaab kahan khada hai.</p>
        {book && <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-slate-300" data-testid="dues-book-line">
          <span data-testid="dues-book-scope">{book.first_line}</span><span>· <span data-testid="dues-book-period">{periodText(book.period)}</span></span>
          <span>· {people(book.summary.count)}</span>
          {loading && <span className="flex items-center gap-1 font-bold text-[#D9B66B]"><Loader2 className="h-3.5 w-3.5 animate-spin" />naya hisaab aa raha hai</span>}
        </p>}
      </header>

      <Legend />
      {options && <DuesBookFilters options={options} filters={filters} changed={isChanged(filters)} onPatch={patch} onReset={() => setFilters(EMPTY)} />}
      {book && canPermission(user, 'reports.dues_advance_book.export') && (
        <div className="grid gap-3 sm:grid-cols-2" data-testid="dues-book-downloads">
          {FILES.map(([kind, Icon, title, about, tone]) => (
            <ScopedControl as="button" type="button" key={kind} policy={{ action: 'export' }} disabled={!!busy} onClick={() => take(kind)} data-testid={`dues-book-download-${kind}`}
              className={`flex min-w-0 items-center gap-3 rounded-2xl px-4 py-3.5 text-left transition-transform duration-150 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-50 ${tone}`}>
              {busy === kind ? <Loader2 className="h-5 w-5 shrink-0 animate-spin" /> : <Icon className="h-5 w-5 shrink-0" />}
              <span className="min-w-0"><b className="block text-sm">{title}</b>
                <span className="block truncate text-[11px] opacity-80" data-testid={`dues-book-download-${kind}-step`}>{busy === kind ? step || 'Shuru ho raha hai…' : about}</span></span>
            </ScopedControl>
          ))}
        </div>
      )}
      {error && <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="dues-book-error">{error}</p>}
      {!book && !error && <p className="flex items-center gap-2 py-8 text-sm text-slate-500" data-testid="dues-book-loading"><Loader2 className="h-4 w-4 animate-spin" />Book khul rahi hai…</p>}

      {book && (
        <section className={`space-y-8 rounded-3xl border border-[#5CC6D6] bg-white p-4 shadow-[0_12px_40px_rgba(16,27,63,0.08)] transition-opacity duration-150 sm:p-7 ${loading ? 'opacity-60' : ''}`} data-testid="dues-book">
          {book.unread.length > 0 && (
            <div role="alert" className="rounded-2xl bg-amber-50 px-4 py-3 text-sm text-amber-900" data-testid="dues-book-unread">
              <b>{book.unread.length} individual ki ledger padhi nahi ja saki, isliye woh is book me nahi hain:</b>
              <ul className="mt-1 list-disc pl-5 text-xs">{book.unread.map(row => <li key={row.party_name}>{row.party_name}: {row.reason}</li>)}</ul>
            </div>
          )}
          <Saar book={book} />
          {book.types.length > 0 && <div className="flex justify-end"><RecentFirstButton on={newest} onToggle={toggleNewest} testId="dues-book-recent-first" /></div>}
          {book.types.map(type => <TypeChapter key={type.type} book={book} type={type} canLedger={canLedger} recent={newest} />)}
          {!book.types.length && <p className="rounded-2xl bg-slate-50 px-5 py-8 text-center text-sm text-slate-600" data-testid="dues-book-empty">In filters me koi individual nahi mila.</p>}
          <Basis basis={book.basis} />
          {book.notes.length > 0 && (
            <div className="text-[11px] leading-relaxed text-slate-500" data-testid="dues-book-notes">
              <b>Ledger ke note:</b> {book.notes.join(' · ')}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
