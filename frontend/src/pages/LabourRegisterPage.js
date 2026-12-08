import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { BarChart3, BellRing, CalendarDays, HardHat, ListChecks, Loader2, Plus, Receipt } from 'lucide-react';
import { toast } from 'sonner';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import { Button } from '../components/ui/button';
import { BudgetPeriod } from '../components/budget/budgetKit';
import { RANGE_PRESETS, presetRange } from '../components/reports/rangeExportKit';
import { LabourEntryForm } from '../components/labour/LabourEntryForm';
import { LabourMonthTable } from '../components/labour/LabourMonthTable';
import { RegisterBillDialog } from '../components/labour/RegisterBillDialog';
import { ContractorReport } from '../components/labour/ContractorReport';
import { HaazriSettings } from '../components/labour/HaazriSettings';
import { SubcontractTab } from '../components/labour/subcontract/SubcontractTab';
import { RejectedBadges } from '../components/RejectedBadge';
import { attendanceText, errText, fieldClass, LR, LrShell, lrApi, StateChips, workText } from '../components/labour/lrKit';
import { LrTiles, useDealNames } from '../components/labour/LrTiles';
import { DealOptions } from '../components/labour/subcontract/DealPick';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

const monthRange = () => presetRange(RANGE_PRESETS.find(p => p.key === 'month') || RANGE_PRESETS[0]);
const STATUS = [['active', 'Chalu'], ['cancelled', 'Cancel'], ['', 'Sab']];
const BILLED = [['', 'Bill: sab'], ['false', 'Bill baaki'], ['true', 'Bill bana']];
const TABS = ['subcontract', 'entries', 'month', 'report', 'summary'];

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

// C6: the site / contractor filter is shared with the Subcontract tab (URL), the tiles open their own list, Bill banao per deal.
const Entries = ({ sites, contractors, onOpen, version, onBill, canBill }) => {
  const [params, setParams] = useSearchParams();
  const [[from, to], setRange] = useState(monthRange);
  const [f, setFilter] = useState(() => ({ site: params.get('site') || '', party: params.get('party') || '', status: 'active', billed: '', deal: '' }));
  const setF = next => {
    const shared = new URLSearchParams(params);
    for (const [key, value] of [['site', next.site], ['party', next.party]]) { if (value) shared.set(key, value); else shared.delete(key); }
    setParams(shared, { replace: true });
    setFilter({ ...next, deal: next.site === f.site && next.party === f.party ? next.deal : '' });
  };
  const deals = useDealNames(f.site, f.party);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const load = useCallback(async () => {
    if (from > to) return;
    setLoading(true);
    try {
      setData(await lrApi.entries({ date_from: from, date_to: to, ...(f.site ? { site_ids: f.site } : {}), ...(f.party ? { party_id: f.party } : {}),
        ...(f.status ? { status: f.status } : {}), ...(f.billed ? { billed: f.billed } : {}), ...(f.deal ? { deal_id: f.deal } : {}) }));
    } catch (e) { toast.error(errText(e, 'Register load nahi hua')); }
    finally { setLoading(false); }
  }, [from, to, f]);
  useEffect(() => { load(); }, [load, version]);
  const totals = data?.totals || {};
  // Entries already come newest first; Recent First off = the same list from the oldest.
  const [newest, toggleNewest] = useRecentFirst('labour_register', true);
  const rows = newest ? data?.entries || [] : [...(data?.entries || [])].reverse();
  return (
    <div className="space-y-4">
      <LrTiles totals={totals} from={from} to={to} billed={f.billed} onPick={billed => setF({ ...f, billed, status: 'active' })} />
      <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="lr-filters">
        <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="lr-period" />
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <select className={fieldClass} value={f.site} onChange={e => setF({ ...f, site: e.target.value })} data-testid="lr-filter-site"><option value="">Sab sites</option>{sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
          <select className={fieldClass} value={f.party} onChange={e => setF({ ...f, party: e.target.value })} data-testid="lr-filter-party"><option value="">Sab contractor</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
          <select className={fieldClass} value={f.status} onChange={e => setF({ ...f, status: e.target.value })} data-testid="lr-filter-status">{STATUS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
          <select className={fieldClass} value={f.billed} onChange={e => setF({ ...f, billed: e.target.value })} data-testid="lr-filter-billed">{BILLED.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        </div>
        {f.site && f.party && deals.length > 0 && <select className={`${fieldClass} sm:max-w-sm`} value={f.deal} onChange={e => setF({ ...f, deal: e.target.value })} data-testid="lr-filter-deal">
          <option value="">Sab deal</option><DealOptions deals={deals} /></select>}
        {canBill && <div className="flex flex-wrap items-center gap-3" data-testid="lr-bill-bar">
          <Button size="sm" disabled={!f.site || !f.party || !(totals.unbilled > 0)} onClick={() => onBill({ site_id: f.site, party_id: f.party, deal_id: f.deal })}
            className="rounded-full bg-emerald-700 text-white hover:bg-emerald-800" data-testid="lr-create-bill"><Receipt className="mr-1.5 h-4 w-4" />Bill banao{f.deal ? ' (is deal ka)' : ''}</Button>
          <span className="text-xs text-slate-500">{!f.site || !f.party ? 'Bill ke liye site aur contractor chuniye.' : totals.unbilled > 0 ? 'Bill baaki entries se bill; ek bill me ek hi deal.' : 'Is filter me bill baaki entry nahi.'}</span>
        </div>}
      </div>
      <div className="flex justify-end"><RecentFirstButton on={newest} onToggle={toggleNewest} testId="lr-recent-first" /></div>
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white" id="lr-list">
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
  const [tab, setTab] = useState(() => { const t = params.get('tab') === 'deals' ? 'subcontract' : params.get('tab'); return TABS.includes(t) ? t : 'entries'; });     // C7: Old Deals tab is gone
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
  const openTab = k => { setTab(k); const next = new URLSearchParams(params); next.set('tab', k); next.delete('open'); setParams(next, { replace: true }); };
  return (
    <LrShell testId="labour-register-page" title={<>Labour Register<RejectedBadges modules={['labour_register']} /></>} subtitle="Mistri, labour, petidar ki haazri aur kaam (sq ft, din, nos). Har entry contractor ka service challan hai: Checking me jati hai, stock nahi hilta, kharcha nahi banta (contractor ka kharcha payment hai). Contractor se shart ho to 'Subcontract · Deals' me deal banaiye: har deal me stage, har stage ka apna tareeka (Fixed milestones, Kaam rate, Haazri rate, koi bhi mix). Bina deal ki entry contractor ki rate list se apne aap deal me jaati hai."
      actions={<>
        <Button onClick={() => openTab('subcontract')} aria-pressed={tab === 'subcontract'} data-testid="lr-tab-subcontract"
          className={`h-11 rounded-full px-5 text-base font-black shadow-md transition-[box-shadow,transform] hover:-translate-y-0.5 ${tab === 'subcontract' ? 'bg-slate-900 text-white ring-2 ring-amber-400 ring-offset-2 hover:bg-slate-800' : 'bg-amber-500 text-slate-950 hover:bg-amber-400'}`}>
          <HardHat className="mr-2 h-5 w-5" />Subcontract · Deals</Button>
        {[['entries', 'Entries', ListChecks], ['month', 'Mahine ki table', CalendarDays], ['report', 'Contractor report', BarChart3], ['summary', 'Shaam 8 baje', BellRing]].map(([k, label, Icon]) => (
          <Button key={k} variant={tab === k ? 'default' : 'outline'} onClick={() => openTab(k)} data-testid={`lr-tab-${k}`} className={tab === k ? 'bg-slate-900 text-white hover:bg-slate-800' : ''}><Icon className="mr-2 h-4 w-4" />{label}</Button>
        ))}
        {rights.bill && <Button variant="outline" onClick={() => setBilling(true)} data-access-permission="finance.bill.create" className="rounded-full border-emerald-300 text-emerald-800 hover:bg-emerald-50" data-testid="lr-bill-btn"><Receipt className="mr-2 h-4 w-4" />Register se bill</Button>}
        {rights.create && <Button onClick={() => setForm({ preset: {} })} data-access-permission={LR.create} className="rounded-full bg-amber-600 text-white hover:bg-amber-700" data-testid="lr-new-btn"><Plus className="mr-2 h-4 w-4" />Nayi entry</Button>}
      </>}>
      {tab === 'entries' && <Entries sites={siteList} contractors={contractors} onOpen={e => setForm({ entry: e })} version={version} canBill={rights.bill} onBill={setBilling} />}
      {tab === 'month' && <LabourMonthTable sites={siteList} contractors={contractors} canCreate={rights.create} onFill={preset => setForm({ preset })} onOpen={e => setForm({ entry: e })} version={version} />}
      {tab === 'subcontract' && <SubcontractTab sites={siteList} contractors={contractors} version={version} canBill={rights.bill} canManage={Boolean(rights.boss)} onOpenEntry={e => setForm({ entry: e })} />}
      {tab === 'report' && <ContractorReport sites={siteList} contractors={contractors} />}
      {tab === 'summary' && <HaazriSettings />}
      <RegisterBillDialog open={Boolean(billing)} preset={billing === true ? null : billing} sites={siteList.filter(s => s.status !== 'inactive')} contractors={contractors} onClose={() => setBilling(false)} onDone={() => setVersion(v => v + 1)} />
      <LabourEntryForm open={Boolean(form)} entry={form?.entry} preset={form?.preset} contractors={contractors} sites={siteList} rights={rights} onClose={close} onSaved={saved} />
    </LrShell>
  );
}
