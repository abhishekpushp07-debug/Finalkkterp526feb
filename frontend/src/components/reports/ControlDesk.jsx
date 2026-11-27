import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight, CheckCircle2, Mail, Radar } from 'lucide-react';
import axios from '../../services/managedAxios';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { useAuth } from '../../context/AuthContext';
import { MorningMailDialog } from './MorningMailDialog';

// O60 on the Reports home: big numbers + red / amber alerts; every card and alert opens the report behind it.
const op = n => `/reports/advanced?open=operations/${n}`;
const CARDS = [
  ['waiting_count', 'Waiting for a decision', op(51), 'warn', s => `Oldest ${Number(s.oldest_waiting_days ?? 0).toLocaleString('en-IN')} days`],
  ['pending_count', 'Waiting for checker', op(55), 'warn', s => formatLedgerMoney(s.pending_amount)],
  ['over_30_count', 'Waiting 30+ days', op(55), 'bad', () => 'Clear the oldest first'],
  ['rejected_count', 'Rejected, not corrected', op(51), 'bad', () => 'Back with the operator'],
  ['exception_count', 'Exceptions', op(56), 'warn', () => 'Late · duplicate · biggest · reversed'],
  ['checked_pct', 'Checked this year', op(50), 'pct', s => `${Number(s.entry_count ?? 0).toLocaleString('en-IN')} entries`],
];
const TONE = {
  bad: ['bg-rose-50 border-rose-200 hover:border-rose-300', 'text-rose-700'],
  warn: ['bg-amber-50 border-amber-200 hover:border-amber-300', 'text-amber-800'],
  good: ['bg-emerald-50/70 border-emerald-200 hover:border-emerald-300', 'text-emerald-700'],
  calm: ['bg-white border-slate-200 hover:border-slate-300', 'text-slate-900'],
};
const toneOf = (kind, v) => (kind === 'pct' ? (v == null ? 'calm' : v >= 90 ? 'good' : v >= 50 ? 'warn' : 'bad') : Number(v) > 0 ? kind : 'good');
const SEV = { high: ['bg-rose-500', 'text-rose-700 bg-rose-50 border-rose-200', 'Act now'], medium: ['bg-amber-500', 'text-amber-800 bg-amber-50 border-amber-200', 'Look today'],
  low: ['bg-slate-400', 'text-slate-600 bg-slate-50 border-slate-200', 'For info'] };
const alertLink = a => (a.area === 'Exceptions' ? op(56) : /30 days/.test(a.alert) ? op(55) : op(51));

const Card = ({ field, name, to, kind, sub, summary, i }) => {
  const value = summary[field], tone = toneOf(kind, value), [box, ink] = TONE[tone];
  return <Link to={to} data-testid={`control-card-${field}`} data-tone={tone} style={{ animationDelay: `${i * 60}ms` }}
    className={`group relative flex flex-col justify-between min-w-0 rounded-2xl border p-3 sm:p-4 transition-[transform,box-shadow,border-color] duration-200 hover:-translate-y-0.5 hover:shadow-md animate-in fade-in slide-in-from-bottom-1 fill-mode-both ${box}`}>
    <span className={`flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider ${ink}`}>
      {tone === 'bad' && <span className="w-1.5 h-1.5 rounded-full bg-rose-500 animate-pulse" aria-hidden="true" />}{name}</span>
    <span className={`mt-2 text-2xl sm:text-3xl font-black tracking-tight tabular-nums ${ink}`} data-testid={`control-card-${field}-value`}>
      {kind === 'pct' ? (value == null ? '—' : `${Number(value).toFixed(1)}%`) : Number(value ?? 0).toLocaleString('en-IN')}</span>
    <span className="mt-1 flex items-end justify-between gap-2 text-xs text-slate-500 min-w-0">
      <span className="line-clamp-2 [overflow-wrap:anywhere]">{sub(summary)}</span><ChevronRight size={14} className="shrink-0 transition-transform duration-150 group-hover:translate-x-0.5" /></span>
  </Link>;
};

const Alerts = ({ alerts }) => (!alerts.length
  ? <p className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800" data-testid="control-alerts-clear">
    <CheckCircle2 size={16} />No alerts — nothing is stuck right now.</p>
  : <ul className="rounded-xl border border-slate-200 bg-white divide-y divide-slate-100 overflow-hidden" data-testid="control-alerts">
    {alerts.map((a, i) => { const [bar, pill, word] = SEV[a.severity] || SEV.low; return <li key={a.alert}>
      <Link to={alertLink(a)} data-testid={`control-alert-${i}`} data-severity={a.severity}
        className="group flex items-center gap-3 pr-4 min-w-0 hover:bg-slate-50 transition-colors duration-150">
        <span className={`self-stretch w-1 shrink-0 ${bar}`} aria-hidden="true" />
        <span className={`hidden sm:inline-block shrink-0 w-[96px] whitespace-nowrap text-center rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${pill}`}>{word}</span>
        <span className="min-w-0 flex-1 py-3">
          <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-400">{a.area}</span>
          <span className="block text-sm font-semibold text-slate-800 [overflow-wrap:anywhere]">{a.alert}</span>
        </span>
        <span className="text-lg font-black tabular-nums text-slate-900" data-testid={`control-alert-${i}-count`}>{Number(a.count).toLocaleString('en-IN')}</span>
        <ChevronRight size={15} className="shrink-0 text-slate-400 transition-transform duration-150 group-hover:translate-x-0.5" />
      </Link></li>; })}
  </ul>);

const MorningMail = () => {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  if (!(user?.is_owner || user?.is_super_admin)) return null;
  return <>
    <button type="button" onClick={() => setOpen(true)} data-testid="control-desk-morning-mail"
      className="ml-auto inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-700 transition-[border-color,background-color] duration-150 hover:border-rose-300 hover:bg-rose-50">
      <Mail size={13} className="text-rose-600" />Morning email</button>
    {open && <MorningMailDialog open={open} onOpenChange={setOpen} />}
  </>;
};

export const ControlDesk = () => {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    axios.get(`${process.env.REACT_APP_BACKEND_URL}/api/reports/operations/summary-dashboard`, { params: { period: 'fy' } })
      .then(r => live && setData(r.data)).catch(() => live && setFailed(true));
    return () => { live = false; };
  }, []);
  if (failed) return <p className="px-5 py-4 text-sm text-slate-500 border-b border-slate-200/90" data-testid="control-desk-unavailable">Control desk could not load — open Operations Summary below.</p>;
  if (!data) return <div className="px-5 py-5 grid grid-cols-[repeat(2,minmax(0,1fr))] sm:grid-cols-[repeat(3,minmax(0,1fr))] gap-3 border-b border-slate-200/90" data-testid="control-desk-loading">
    {CARDS.map(([field]) => <div key={field} className="h-[112px] rounded-2xl bg-slate-100 animate-pulse" />)}</div>;
  const summary = data.sections?.summary || {};
  return <div className="px-5 py-5 space-y-4 border-b border-slate-200/90 bg-gradient-to-b from-slate-50 to-white" data-testid="control-desk">
    <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-slate-500" data-testid="control-desk-period">
      <Radar size={14} className="text-rose-600" /><span className="font-semibold text-slate-700">Control desk</span>
      <span>Entries {data.period?.from} → {data.period?.to} · waiting position on {data.period?.to}</span><MorningMail /></p>
    <div className="grid grid-cols-[repeat(2,minmax(0,1fr))] sm:grid-cols-[repeat(3,minmax(0,1fr))] gap-3">
      {CARDS.map(([field, name, to, kind, sub], i) => <Card key={field} field={field} name={name} to={to} kind={kind} sub={sub} summary={summary} i={i} />)}
    </div>
    <Alerts alerts={data.sections?.alerts || []} />
  </div>;
};
