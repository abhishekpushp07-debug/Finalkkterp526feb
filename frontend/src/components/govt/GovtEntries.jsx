import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Loader2, Plus } from 'lucide-react';
import { toast } from 'sonner';
import { formatCurrency, formatDate } from '../../services/api';
import { Button } from '../ui/button';
import { BudgetPeriod } from '../budget/budgetKit';
import { RANGE_PRESETS, presetRange } from '../reports/rangeExportKit';
import { errText, fieldClass } from '../labour/lrKit';
import { CheckChip } from '../trips/AgreementsPanel';
import { govtApi } from '../trips/tripKit';
import { GovtForm } from './GovtForm';

const monthRange = () => presetRange(RANGE_PRESETS.find(p => p.key === 'month') || RANGE_PRESETS[0]);
const HEAD = ['Date', 'Bill', 'Site', 'Govt vibhag', 'Kis cheez ka', 'Demand no', 'Rakam', 'Aakhri tareekh', 'Haal'];

const Tiles = ({ totals, kinds }) => (
  <div className="flex flex-wrap gap-3" data-testid="gd-tiles">
    {[['entries', 'Demands', totals.entries || 0], ['amount', 'Kul demand', formatCurrency(totals.amount)],
      ...Object.entries(totals.by_kind || {}).map(([k, v]) => [`kind-${k}`, kinds[k] || k, formatCurrency(v)])].map(([k, label, value]) => (
      <div key={k} className="min-w-[160px] flex-1 rounded-2xl border border-slate-200 bg-white p-4" data-testid={`gd-tile-${k}`}>
        <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
        <p className="mt-1 text-xl font-black tabular-nums text-slate-900">{value}</p>
      </div>))}
  </div>
);

const Row = ({ e, onOpen }) => (
  <tr onClick={() => onOpen(e)} className="cursor-pointer border-b border-slate-100 transition-colors last:border-0 hover:bg-sky-50/60" data-testid={`gd-row-${e.id}`}>
    <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{formatDate(e.bill_date)}</td>
    <td className="whitespace-nowrap px-4 py-3 font-bold text-slate-900">{e.bill_no}</td>
    <td className="px-4 py-3 text-slate-700">{e.site_name}</td>
    <td className="px-4 py-3 font-semibold text-slate-900">{e.party_name}</td>
    <td className="px-4 py-3 text-slate-700">{e.govt_kind_label}{e.govt_detail && <p className="text-[11px] text-slate-500">{e.govt_detail}</p>}</td>
    <td className="px-4 py-3 font-mono text-xs text-slate-600">{e.govt_demand_no || '—'}</td>
    <td className={`whitespace-nowrap px-4 py-3 text-right font-black tabular-nums ${e.checked_status === 'rejected' ? 'text-slate-400 line-through' : ''}`} data-testid={`gd-row-amount-${e.id}`}>{formatCurrency(e.grand_total)}</td>
    <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{formatDate(e.due_date)}</td>
    <td className="px-4 py-3"><CheckChip status={e.checked_status} testId={`gd-row-state-${e.id}`} /></td>
  </tr>
);

// Govt demands: each row is the bill; a wrong one is Rejected in Checking (like every bill).
export const GovtEntries = ({ parties, sites, kinds, rights }) => {
  const [[from, to], setRange] = useState(monthRange);
  const [f, setF] = useState({ site: '', party: '', kind: '' });
  const [data, setData] = useState(null);
  const [form, setForm] = useState(null);
  const [params, setParams] = useSearchParams();
  const asked = useRef(0);
  const load = useCallback(async () => {
    if (from > to) return;
    const mine = ++asked.current;     // only the latest filter's answer is shown
    setData(null);
    try {
      const got = await govtApi.entries({ date_from: from, date_to: to, ...(f.site ? { site_ids: f.site } : {}), ...(f.party ? { party_id: f.party } : {}), ...(f.kind ? { kind: f.kind } : {}) });
      if (mine === asked.current) setData(got);
    } catch (e) { if (mine === asked.current) { toast.error(errText(e, 'List load nahi hui')); setData({ entries: [], totals: {} }); } }
  }, [from, to, f]);
  useEffect(() => { load(); }, [load]);
  const wanted = params.get('open');
  useEffect(() => { if (wanted) govtApi.entry(wanted).then(d => setForm({ entry: d.entry })).catch(e => toast.error(errText(e, 'Demand nahi mili'))); }, [wanted]);
  const close = () => { setForm(null); if (wanted) setParams({}, { replace: true }); };
  const rows = data?.entries || [];
  const pick = (key, list, all) => (
    <select className={fieldClass} value={f[key]} onChange={e => setF({ ...f, [key]: e.target.value })} data-testid={`gd-filter-${key}`}>
      <option value="">{all}</option>{list.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
  );
  return (
    <div className="space-y-4">
      <Tiles totals={data?.totals || {}} kinds={kinds} />
      <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="gd-filters">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="gd-period" />
          {rights.create && rights.bill && <Button onClick={() => setForm({})} data-access-permission="finance.bill.create" className="rounded-full bg-sky-700 text-white hover:bg-sky-800" data-testid="gd-new-btn"><Plus className="mr-2 h-4 w-4" />Nayi govt demand</Button>}
        </div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {pick('site', sites.map(s => [s.id, s.name]), 'Sab sites')}{pick('party', parties.map(p => [p.id, p.name]), 'Sab vibhag')}{pick('kind', Object.entries(kinds), 'Sab cheezein')}
        </div>
      </div>
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
        {!data ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
          <table className="w-full min-w-[1050px] text-sm" data-testid="gd-table">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr>{HEAD.map((h, i) => <th key={h} className={`px-4 py-3 ${i === 6 ? 'text-right' : ''}`}>{h}</th>)}</tr></thead>
            <tbody>
              {rows.map(e => <Row key={e.id} e={e} onOpen={x => setForm({ entry: x })} />)}
              {!rows.length && <tr><td colSpan={HEAD.length} className="px-4 py-12 text-center text-slate-500" data-testid="gd-empty">Is period me koi govt demand nahi.</td></tr>}
            </tbody>
          </table>)}
      </div>
      <GovtForm open={Boolean(form)} entry={form?.entry} parties={parties} sites={sites} kinds={kinds} rights={rights} onClose={close} onSaved={() => { close(); load(); }} />
    </div>
  );
};
