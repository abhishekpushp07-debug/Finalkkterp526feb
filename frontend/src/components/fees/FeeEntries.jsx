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
import { feeApi } from '../trips/tripKit';
import { FeeForm } from './FeeForm';

const monthRange = () => presetRange(RANGE_PRESETS.find(p => p.key === 'month') || RANGE_PRESETS[0]);
const HEAD = ['Date', 'Bill', 'Site', 'Consultant', 'Kaam / stage / visit', 'Unka bill no', 'Fees', 'GST', 'Kul', 'TDS katega', 'Haal'];

const Tiles = ({ totals }) => (
  <div className="grid grid-cols-2 gap-3 sm:grid-cols-5" data-testid="fe-tiles">
    {[['entries', 'Entries', totals.entries || 0], ['amount', 'Fees', formatCurrency(totals.amount)], ['gst', 'GST', formatCurrency(totals.gst)],
      ['grand', 'Kul (dena hai)', formatCurrency(totals.grand_total)], ['tds', 'TDS katega', formatCurrency(totals.tds)]].map(([k, label, value]) => (
      <div key={k} className="rounded-2xl border border-slate-200 bg-white p-4" data-testid={`fe-tile-${k}`}>
        <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
        <p className="mt-1 text-xl font-black tabular-nums text-slate-900">{value}</p>
      </div>))}
  </div>
);

const Row = ({ e, onOpen }) => {
  const off = e.checked_status === 'rejected';
  return (
    <tr onClick={() => onOpen(e)} className="cursor-pointer border-b border-slate-100 transition-colors last:border-0 hover:bg-sky-50/60" data-testid={`fe-row-${e.id}`}>
      <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{formatDate(e.bill_date)}</td>
      <td className="whitespace-nowrap px-4 py-3 font-bold text-slate-900">{e.bill_no}</td>
      <td className="px-4 py-3 text-slate-700">{e.site_name}</td>
      <td className="px-4 py-3 font-semibold text-slate-900">{e.party_name}</td>
      <td className="px-4 py-3 text-slate-700">{e.fee_work}</td>
      <td className="px-4 py-3 font-mono text-xs text-slate-600">{e.supplier_invoice_no || '—'}</td>
      <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums">{formatCurrency(e.subtotal)}</td>
      <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-slate-600">{formatCurrency(e.gst_amount)}</td>
      <td className={`whitespace-nowrap px-4 py-3 text-right font-black tabular-nums ${off ? 'text-slate-400 line-through' : ''}`} data-testid={`fe-row-amount-${e.id}`}>{formatCurrency(e.grand_total)}</td>
      <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-slate-600">{e.fee_tds_expected > 0 ? formatCurrency(e.fee_tds_expected) : '—'}</td>
      <td className="px-4 py-3"><CheckChip status={e.checked_status} testId={`fe-row-state-${e.id}`} /></td>
    </tr>
  );
};

// Fee entries: each row is the consultant's bill; a wrong one is Rejected in Checking (like every bill).
export const FeeEntries = ({ parties, sites, rights }) => {
  const [[from, to], setRange] = useState(monthRange);
  const [f, setF] = useState({ site: '', party: '' });
  const [data, setData] = useState(null);
  const [form, setForm] = useState(null);
  const [params, setParams] = useSearchParams();
  const asked = useRef(0);
  const load = useCallback(async () => {
    if (from > to) return;
    const mine = ++asked.current;     // only the latest filter's answer is shown
    setData(null);
    try {
      const got = await feeApi.entries({ date_from: from, date_to: to, ...(f.site ? { site_ids: f.site } : {}), ...(f.party ? { party_id: f.party } : {}) });
      if (mine === asked.current) setData(got);
    } catch (e) { if (mine === asked.current) { toast.error(errText(e, 'List load nahi hui')); setData({ entries: [], totals: {} }); } }
  }, [from, to, f]);
  useEffect(() => { load(); }, [load]);
  const wanted = params.get('open');
  useEffect(() => { if (wanted) feeApi.entry(wanted).then(d => setForm({ entry: d.entry })).catch(e => toast.error(errText(e, 'Fee entry nahi mili'))); }, [wanted]);
  const close = () => { setForm(null); if (wanted) setParams({}, { replace: true }); };
  const rows = data?.entries || [];
  const pick = (key, list, all) => (
    <select className={fieldClass} value={f[key]} onChange={e => setF({ ...f, [key]: e.target.value })} data-testid={`fe-filter-${key}`}>
      <option value="">{all}</option>{list.map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</select>
  );
  return (
    <div className="space-y-4">
      <Tiles totals={data?.totals || {}} />
      <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="fe-filters">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="fe-period" />
          {rights.create && rights.bill && <Button onClick={() => setForm({})} data-access-permission="finance.bill.create" className="rounded-full bg-sky-700 text-white hover:bg-sky-800" data-testid="fe-new-btn"><Plus className="mr-2 h-4 w-4" />Nayi fee entry</Button>}
        </div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">{pick('site', sites, 'Sab sites')}{pick('party', parties, 'Sab consultants')}</div>
      </div>
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
        {!data ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
          <table className="w-full min-w-[1150px] text-sm" data-testid="fe-table">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr>{HEAD.map((h, i) => <th key={h} className={`px-4 py-3 ${i >= 6 && i <= 9 ? 'text-right' : ''}`}>{h}</th>)}</tr></thead>
            <tbody>
              {rows.map(e => <Row key={e.id} e={e} onOpen={x => setForm({ entry: x })} />)}
              {!rows.length && <tr><td colSpan={HEAD.length} className="px-4 py-12 text-center text-slate-500" data-testid="fe-empty">Is period me koi fee entry nahi.</td></tr>}
            </tbody>
          </table>)}
      </div>
      <FeeForm open={Boolean(form)} entry={form?.entry} parties={parties} sites={sites} rights={rights} onClose={close} onSaved={() => { close(); load(); }} />
    </div>
  );
};
