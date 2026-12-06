import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { BarChart3, BellRing, CalendarDays, HardHat, Layers, ListChecks, Loader2, Plus, Receipt } from 'lucide-react';
import { toast } from 'sonner';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import { Button } from '../components/ui/button';
import { BudgetPeriod, SumTile } from '../components/budget/budgetKit';
import { RANGE_PRESETS, presetRange } from '../components/reports/rangeExportKit';
import { LabourEntryForm } from '../components/labour/LabourEntryForm';
import { LabourMonthTable } from '../components/labour/LabourMonthTable';
import { RegisterBillDialog } from '../components/labour/RegisterBillDialog';
import { ContractorReport } from '../components/labour/ContractorReport';
import { HaazriSettings } from '../components/labour/HaazriSettings';
import { DealsTab } from '../components/labour/DealsTab';
import { SubcontractTab } from '../components/labour/subcontract/SubcontractTab';
import { KistBillDialog } from '../components/labour/KistBillDialog';
import { RejectedBadges } from '../components/RejectedBadge';
import { attendanceText, errText, fieldClass, LR, LrShell, lrApi, StateChips, workText } from '../components/labour/lrKit';

const monthRange = () => presetRange(RANGE_PRESETS.find(p => p.key === 'month') || RANGE_PRESETS[0]);
const STATUS = [['active', 'Chalu'], ['cancelled', 'Cancel'], ['', 'Sab']];
const BILLED = [['', 'Bill: sab'], ['false', 'Bill baaki'], ['true', 'Bill bana']];

const Row = ({ entry, onOpen }) => (
  <tr onClick={() => onOpen(entry)} data-testid={`lr-row-${entry.id}`}
    className={`cursor-pointer border-b border-slate-100 transition-colors last:border-0 hover:bg-amber-50/60 ${entry.status === 'cancelled' ? 'opacity-60' : ''}`}>
    <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{formatDate(entry.entry_date)}</td>
    <td className="whitespace-nowrap px-4 py-3 font-bold text-slate-900">{entry.entry_no}</td>
    <td className="px-4 py-3 text-slate-700">{entry.site_name}</td>
    <td className="px-4 py-3 font-semibold text-slate-900">{entry.party_name}{entry.deal_part_name && <p className="text-[11px] font-medium text-slate-500" data-testid={`lr-row-part-${entry.id}`}>Hissa: {entry.deal_part_name}</p>}
      {entry.work_name && <p className="text-[11px] font-medium text-sky-700" data-testid={`lr-row-work-${entry.id}`}>Kaam: {entry.work_name}</p>}</td>
    <td className={`px-4 py-3 ${['attendance', 'both'].includes(entry.charge_on) ? 'text-slate-900' : 'text-slate-500'}`}>{attendanceText(entry.attendance)}</td>
    <td className={`px-4 py-3 ${['work', 'both'].includes(entry.charge_on) ? 'text-slate-900' : 'text-slate-500'}`}>{workText(entry.work)}</td>
    <td className={`whitespace-nowrap px-4 py-3 text-right font-black tabular-nums ${entry.status === 'cancelled' || entry.checked_status === 'rejected' ? 'line-through text-slate-400' : ''}`} data-testid={`lr-row-amount-${entry.id}`}>{formatCurrency(entry.total_amount)}</td>
    <td className="px-4 py-3"><StateChips entry={entry} testId={`lr-row-state-${entry.id}`} /></td>
    <td className="whitespace-nowrap px-4 py-3 text-slate-500">{entry.created_by_name}</td>
  </tr>
);

const Entries = ({ sites, contractors, onOpen, version }) => {
  const [[from, to], setRange] = useState(monthRange);
  const [f, setF] = useState({ site: '', party: '', status: 'active', billed: '' });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const load = useCallback(async () => {
    if (from > to) return;
    setLoading(true);
    try {
      setData(await lrApi.entries({ date_from: from, date_to: to, ...(f.site ? { site_ids: f.site } : {}), ...(f.party ? { party_id: f.party } : {}),
        ...(f.status ? { status: f.status } : {}), ...(f.billed ? { billed: f.billed } : {}) }));
    } catch (e) { toast.error(errText(e, 'Register load nahi hua')); }
    finally { setLoading(false); }
  }, [from, to, f]);
  useEffect(() => { load(); }, [load, version]);
  const totals = data?.totals || {};
  const rows = data?.entries || [];
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <SumTile label="Kul kaam ki rakam" value={formatCurrency(totals.amount || 0)} tone="amber" sub={`${from} se ${to}`} testId="lr-total" />
        <SumTile label="Bill baaki" value={formatCurrency(totals.unbilled || 0)} tone="red" testId="lr-total-unbilled" />
        <SumTile label="Bill bana" value={formatCurrency(totals.billed || 0)} tone="green" testId="lr-total-billed" />
        <SumTile label="Entries" value={totals.entries ?? '—'} sub={totals.cancelled || totals.rejected ? [totals.cancelled && `${totals.cancelled} cancel`, totals.rejected && `${totals.rejected} Rejected`].filter(Boolean).join(' · ') + ' (jod me nahi)' : 'Kharcha nahi: kharcha payment par'} testId="lr-total-entries" />
      </div>
      <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="lr-filters">
        <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="lr-period" />
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <select className={fieldClass} value={f.site} onChange={e => setF({ ...f, site: e.target.value })} data-testid="lr-filter-site"><option value="">Sab sites</option>{sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
          <select className={fieldClass} value={f.party} onChange={e => setF({ ...f, party: e.target.value })} data-testid="lr-filter-party"><option value="">Sab contractor</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
          <select className={fieldClass} value={f.status} onChange={e => setF({ ...f, status: e.target.value })} data-testid="lr-filter-status">{STATUS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
          <select className={fieldClass} value={f.billed} onChange={e => setF({ ...f, billed: e.target.value })} data-testid="lr-filter-billed">{BILLED.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        </div>
      </div>
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
        {loading ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
          <table className="w-full min-w-[1100px] text-sm" data-testid="lr-table">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr>{['Date', 'LR No', 'Site', 'Contractor', 'Haazri', 'Kaam', 'Rakam', 'Haal', 'Kisne bhari'].map((h, i) => <th key={h} className={`px-4 py-3 ${i === 6 ? 'text-right' : ''}`}>{h}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map(e => <Row key={e.id} entry={e} onOpen={onOpen} />)}
              {!rows.length && <tr><td colSpan={9} className="px-4 py-12 text-center text-slate-500" data-testid="lr-empty">Is period me koi register entry nahi.</td></tr>}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default function LabourRegisterPage() {
  const { sites } = useSite();
  const [params, setParams] = useSearchParams();
  const [tab, setTab] = useState(() => (['deals', 'subcontract'].includes(params.get('tab')) ? params.get('tab') : 'entries'));
  const [kist, setKist] = useState(null);
  const [contractors, setContractors] = useState([]);
  const [rights, setRights] = useState({});
  const [form, setForm] = useState(null);
  const [billing, setBilling] = useState(false);
  const [version, setVersion] = useState(0);
  const siteList = (sites || []).filter(s => s.id);
  useEffect(() => { lrApi.contractors().then(d => { setContractors(d.contractors || []); setRights(d.rights || {}); }).catch(e => toast.error(errText(e, 'Contractor list load nahi hui'))); }, []);
  const wanted = params.get('open');
  useEffect(() => { if (wanted) lrApi.entry(wanted).then(d => setForm({ entry: d.entry })).catch(e => toast.error(errText(e, 'Entry nahi mili'))); }, [wanted]);
  const close = () => { setForm(null); if (wanted) setParams({}, { replace: true }); };
  const saved = () => { close(); setVersion(v => v + 1); };
  return (
    <LrShell testId="labour-register-page" title={<>Labour Register<RejectedBadges modules={['labour_register']} /></>} subtitle="Mistri, labour, petidar ki haazri aur kaam (sq ft, din, nos). Har entry contractor ka service challan hai: Checking me jati hai, stock nahi hilta, kharcha nahi banta (contractor ka kharcha payment hai). Subcontractor se shart ho to 'Subcontract' tab me Work par Subcontract banaiye: Fixed (milestones / kist), Kaam rate, Haazri rate. Old Deals sirf dekhne ke liye hain."
      actions={<>
        {[['entries', 'Entries', ListChecks], ['month', 'Mahine ki table', CalendarDays], ['subcontract', 'Subcontract', HardHat], ['deals', 'Old Deals', Layers], ['report', 'Contractor report', BarChart3], ['summary', 'Shaam 8 baje', BellRing]].map(([k, label, Icon]) => (
          <Button key={k} variant={tab === k ? 'default' : 'outline'} onClick={() => setTab(k)} data-testid={`lr-tab-${k}`} className={tab === k ? 'bg-slate-900 text-white hover:bg-slate-800' : k === 'subcontract' ? 'border-amber-400 font-bold text-amber-800 hover:bg-amber-50' : ''}><Icon className="mr-2 h-4 w-4" />{label}</Button>
        ))}
        {rights.bill && <Button variant="outline" onClick={() => setBilling(true)} data-access-permission="finance.bill.create" className="rounded-full border-emerald-300 text-emerald-800 hover:bg-emerald-50" data-testid="lr-bill-btn"><Receipt className="mr-2 h-4 w-4" />Register se bill</Button>}
        {rights.create && <Button onClick={() => setForm({ preset: {} })} data-access-permission={LR.create} className="rounded-full bg-amber-600 text-white hover:bg-amber-700" data-testid="lr-new-btn"><Plus className="mr-2 h-4 w-4" />Nayi entry</Button>}
      </>}>
      {tab === 'entries' && <Entries sites={siteList} contractors={contractors} onOpen={e => setForm({ entry: e })} version={version} />}
      {tab === 'month' && <LabourMonthTable sites={siteList} contractors={contractors} canCreate={rights.create} onFill={preset => setForm({ preset })} onOpen={e => setForm({ entry: e })} version={version} />}
      {tab === 'deals' && <DealsTab sites={siteList} contractors={contractors} canBill={rights.bill} version={version} onKist={setKist} />}
      {tab === 'subcontract' && <SubcontractTab sites={siteList} contractors={contractors} version={version} canBill={rights.bill} />}
      {tab === 'report' && <ContractorReport sites={siteList} contractors={contractors} />}
      {tab === 'summary' && <HaazriSettings />}
      <RegisterBillDialog open={billing} sites={siteList.filter(s => s.status !== 'inactive')} contractors={contractors} onClose={() => setBilling(false)} onDone={() => setVersion(v => v + 1)} />
      <KistBillDialog open={Boolean(kist)} preset={kist} sites={siteList.filter(s => s.status !== 'inactive')} contractors={contractors} onClose={() => setKist(null)} onDone={() => setVersion(v => v + 1)} />
      <LabourEntryForm open={Boolean(form)} entry={form?.entry} preset={form?.preset} contractors={contractors} sites={siteList} rights={rights} onClose={close} onSaved={saved} />
    </LrShell>
  );
}
