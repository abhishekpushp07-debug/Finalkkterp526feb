import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Loader2, Plus, Receipt } from 'lucide-react';
import { toast } from 'sonner';
import { useSite } from '../../context/SiteContext';
import { formatCurrency, formatDate } from '../../services/api';
import { Button } from '../ui/button';
import { BudgetPeriod } from '../budget/budgetKit';
import { RANGE_PRESETS, presetRange } from '../reports/rangeExportKit';
import { RejectedBadges } from '../RejectedBadge';
import { errText, fieldClass, LrShell, StateChips } from '../labour/lrKit';
import { linesText } from './tripKit';
import { UsageForm } from './TripForm';
import { UsageBillDialog } from './TripBillDialog';

const monthRange = () => presetRange(RANGE_PRESETS.find(p => p.key === 'month') || RANGE_PRESETS[0]);
const STATUS = [['active', 'Chalu'], ['cancelled', 'Cancel'], ['', 'Sab']];
const BILLED = [['', 'Bill: sab'], ['false', 'Bill baaki'], ['true', 'Bill bana']];

const Tiles = ({ book, totals }) => (
  <div className="grid grid-cols-2 gap-3 sm:grid-cols-5" data-testid={`${book.p}-tiles`}>
    {[['trips', book.ones[0].toUpperCase() + book.ones.slice(1), totals.entries || 0], ['amount', 'Rakam', formatCurrency(totals.amount)], ['unbilled', 'Bill baaki', formatCurrency(totals.unbilled)],
      ['billed', 'Bill bana', formatCurrency(totals.billed)], ['cuts', 'Katauti', formatCurrency(totals.cuts)]].map(([k, label, value]) => (
      <div key={k} className="rounded-2xl border border-slate-200 bg-white p-4" data-testid={`${book.p}-tile-${k}`}>
        <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
        <p className="mt-1 text-xl font-black tabular-nums text-slate-900">{value}</p>
      </div>
    ))}
  </div>
);

const Row = ({ book, entry: t, onOpen }) => {
  const off = t.status === 'cancelled' || t.checked_status === 'rejected';
  return (
    <tr onClick={() => onOpen(t)} data-testid={`${book.p}-row-${t.id}`}
      className={`cursor-pointer border-b border-slate-100 transition-colors last:border-0 hover:bg-sky-50/60 ${t.status === 'cancelled' ? 'opacity-60' : ''}`}>
      <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{formatDate(t.entry_date)}</td>
      <td className="whitespace-nowrap px-4 py-3 font-bold text-slate-900">{t.entry_no}</td>
      <td className="px-4 py-3 text-slate-700">{t.site_name}</td>
      <td className="px-4 py-3 font-semibold text-slate-900">{t.party_name}</td>
      {book.columns.map(([h, cell]) => <td key={h} className="px-4 py-3 text-slate-700">{cell(t)}</td>)}
      <td className="px-4 py-3 text-slate-700">{linesText(t.lines)}</td>
      <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-rose-700">{t.cut_amount > 0 ? formatCurrency(t.cut_amount) : '—'}</td>
      <td className={`whitespace-nowrap px-4 py-3 text-right font-black tabular-nums ${off ? 'line-through text-slate-400' : ''}`} data-testid={`${book.p}-row-amount-${t.id}`}>{formatCurrency(t.total_amount)}</td>
      <td className="px-4 py-3"><StateChips entry={t} testId={`${book.p}-row-state-${t.id}`} /></td>
    </tr>
  );
};

const Entries = ({ book, sites, parties, onOpen, version }) => {
  const [[from, to], setRange] = useState(monthRange);
  const [f, setF] = useState({ site: '', party: '', status: 'active', billed: '' });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const load = useCallback(async () => {
    if (from > to) return;
    setLoading(true);
    try {
      setData(await book.api.entries({ date_from: from, date_to: to, ...(f.site ? { site_ids: f.site } : {}), ...(f.party ? { party_id: f.party } : {}),
        ...(f.status ? { status: f.status } : {}), ...(f.billed ? { billed: f.billed } : {}) }));
    } catch (e) { toast.error(errText(e, 'List load nahi hui')); } finally { setLoading(false); }
  }, [from, to, f, book]);
  useEffect(() => { load(); }, [load, version]);
  const rows = data?.entries || [];
  const head = ['Date', book.noLabel, 'Site', book.who, ...book.columns.map(c => c[0]), book.lineLabel, 'Katauti', 'Rakam', 'Haal'];
  const pick = (key, list, all) => (
    <select className={fieldClass} value={f[key]} onChange={e => setF({ ...f, [key]: e.target.value })} data-testid={`${book.p}-filter-${key}`}>
      {all && <option value="">{all}</option>}{list.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
  );
  return (
    <div className="space-y-4">
      <Tiles book={book} totals={data?.totals || {}} />
      <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid={`${book.p}-filters`}>
        <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId={`${book.p}-period`} />
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {pick('site', sites.map(s => [s.id, s.name]), 'Sab sites')}{pick('party', parties.map(t => [t.id, t.name]), `Sab ${book.who.toLowerCase()}`)}
          {pick('status', STATUS)}{pick('billed', BILLED)}
        </div>
      </div>
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
        {loading ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
          <table className="w-full min-w-[1150px] text-sm" data-testid={`${book.p}-table`}>
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr>{head.map((h, i) => <th key={h} className={`px-4 py-3 ${i === head.length - 3 || i === head.length - 2 ? 'text-right' : ''}`}>{h}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map(t => <Row key={t.id} book={book} entry={t} onOpen={onOpen} />)}
              {!rows.length && <tr><td colSpan={head.length} className="px-4 py-12 text-center text-slate-500" data-testid={`${book.p}-empty`}>Is period me koi {book.one} nahi.</td></tr>}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

// One usage register screen (Trip, Kiraya): the list with tiles and filters, the entry form, and 'Register se bill'.
export const Tabs = ({ book, views, view, onPick }) => (
  <div className="inline-flex rounded-full border border-slate-200 bg-white p-1" data-testid={`${book.p}-tabs`}>
    {[['register', book.registerTab], ...views.map(v => [v.key, v.label])].map(([k, label]) => (
      <button key={k} type="button" onClick={() => onPick(k)} data-testid={`${book.p}-tab-${k}`}
        className={`rounded-full px-4 py-1.5 text-sm font-bold transition-colors ${view === k ? 'bg-sky-700 text-white' : 'text-slate-600 hover:bg-slate-100'}`}>{label}</button>))}
  </div>
);

// views: extra screens of the same book (Kiraya: monthly agreements), shown as tabs beside the register.
export const UsageRegister = ({ book, testId, views = [] }) => {
  const { sites } = useSite();
  const [params, setParams] = useSearchParams();
  const [parties, setParties] = useState([]);
  const [ready, setReady] = useState(false);
  const [rights, setRights] = useState({});
  const [form, setForm] = useState(null);
  const [billing, setBilling] = useState(false);
  const [version, setVersion] = useState(0);
  const siteList = (sites || []).filter(s => s.id);
  useEffect(() => { book.api.parties().then(d => { setParties(d.parties); setRights(d.rights); setReady(true); }).catch(e => toast.error(errText(e, `${book.who} list load nahi hui`))); }, [book]);
  const wanted = params.get('open');
  useEffect(() => { if (wanted) book.api.entry(wanted).then(d => setForm({ entry: d.entry })).catch(e => toast.error(errText(e, 'Entry nahi mili'))); }, [wanted, book]);
  const close = () => { setForm(null); if (wanted) setParams({}, { replace: true }); };
  const saved = () => { close(); setVersion(v => v + 1); };
  const view = views.some(v => v.key === params.get('view')) ? params.get('view') : 'register';
  const pickView = k => setParams(k === 'register' ? {} : { view: k }, { replace: true });
  const Other = views.find(v => v.key === view)?.View;
  return (
    <LrShell testId={testId} eyebrow={book.eyebrow} title={<>{book.name}<RejectedBadges modules={[book.key]} /></>} subtitle={book.subtitle}
      actions={!Other && <>
        {rights.bill && <Button variant="outline" onClick={() => setBilling(true)} data-access-permission="finance.bill.create" className="rounded-full border-emerald-300 text-emerald-800 hover:bg-emerald-50" data-testid={`${book.p}-bill-btn`}><Receipt className="mr-2 h-4 w-4" />{book.billLabel}</Button>}
        {rights.create && <Button onClick={() => setForm({})} data-access-permission={book.create} className="rounded-full bg-sky-700 text-white hover:bg-sky-800" data-testid={`${book.p}-new-btn`}><Plus className="mr-2 h-4 w-4" />{book.newLabel}</Button>}
      </>}>
      {ready && !parties.length && <p className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900" data-testid={`${book.p}-no-party`}>Abhi koi {book.who.toLowerCase()} nahi. Parties me party type banaiye jiska hisaab '{book.model}' ho (Parties → Hisaab ka tareeka), phir us type ki party aur uski service jodiye.</p>}
      {views.length > 0 && <Tabs book={book} views={views} view={view} onPick={pickView} />}
      {Other ? <Other book={book} parties={parties} sites={siteList} rights={rights} /> : <>
        <Entries book={book} sites={siteList} parties={parties} onOpen={t => setForm({ entry: t })} version={version} />
        <UsageBillDialog book={book} open={billing} parties={parties} onClose={() => setBilling(false)} onDone={() => setVersion(v => v + 1)} />
        <UsageForm book={book} open={Boolean(form)} entry={form?.entry} parties={parties} sites={siteList} rights={rights} onClose={close} onSaved={saved} />
      </>}
    </LrShell>
  );
};
