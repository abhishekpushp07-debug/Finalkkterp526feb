import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { BarChart3, Loader2, Paperclip, Plus, Search, Users } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import { useSite, siteLabel } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import { isMyEntry } from '../services/makerChecker';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { BudgetPeriod, SumTile } from '../components/budget/budgetKit';
import { RANGE_PRESETS, presetRange } from '../components/reports/rangeExportKit';
import { PcEntryDialog } from '../components/pc/PcEntryDialog';
import { cashText, errText, KindChip, NoPcRight, PC, pcApi, PcShell, StatusChip } from '../components/pc/pcKit';

const yearRange = () => presetRange(RANGE_PRESETS.find(p => p.key === 'year'));
const ALL = 'all';
const Pick = ({ value, onChange, options, testId, width = 'w-full sm:w-44' }) => (
  <Select value={value} onValueChange={onChange}>
    <SelectTrigger className={`h-10 bg-white ${width}`} data-testid={testId}><SelectValue /></SelectTrigger>
    <SelectContent>{options.map(([v, label]) => <SelectItem key={v} value={v} data-testid={`${testId}-${v}`}>{label}</SelectItem>)}</SelectContent>
  </Select>
);

const Row = ({ entry, onOpen }) => (
  <tr onClick={() => onOpen(entry)} data-testid={`pc-row-${entry.id}`}
    className={`cursor-pointer border-b border-slate-100 transition-colors last:border-0 hover:bg-teal-50/50 ${entry.counted === false ? 'opacity-60' : ''}`}>
    <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{formatDate(entry.pc_date)}</td>
    <td className="whitespace-nowrap px-4 py-3 font-bold text-slate-900">{entry.pc_no}<KindChip entry={entry} />{entry.attachments?.length > 0 && <span data-testid={`pc-row-photos-${entry.id}`} title="Parchi / photos" className="ml-1.5 inline-flex items-center gap-0.5 rounded-full bg-teal-50 px-1.5 py-0.5 text-[10px] font-bold text-teal-800"><Paperclip className="h-3 w-3" />{entry.attachments.length}</span>}</td>
    <td className="px-4 py-3 text-slate-700">{entry.site_name}</td>
    <td className="px-4 py-3 font-semibold text-slate-900">{entry.officer_name}</td>
    <td className={`whitespace-nowrap px-4 py-3 text-right font-black tabular-nums ${entry.amount < 0 ? 'text-rose-700' : 'text-slate-900'} ${entry.counted === false ? 'line-through' : ''}`} data-testid={`pc-row-amount-${entry.id}`}>{formatCurrency(entry.amount)}</td>
    <td className="whitespace-nowrap px-4 py-3"><span className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${entry.is_cash ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-700'}`}>{cashText(entry.is_cash)}</span></td>
    <td className="px-4 py-3 text-slate-600">{entry.given_by || '—'}</td>
    <td className="max-w-[220px] truncate px-4 py-3 text-slate-600" title={entry.remarks || ''}>{entry.remarks || '—'}</td>
    <td className="whitespace-nowrap px-4 py-3"><StatusChip status={entry.checked_status} testId={`pc-row-status-${entry.id}`} /></td>
    <td className="whitespace-nowrap px-4 py-3 text-slate-500">{entry.created_by_name}</td>
  </tr>
);

export default function PcPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { sites } = useSite();
  const [params, setParams] = useSearchParams();
  const [[from, to], setRange] = useState(yearRange);
  const [filters, setFilters] = useState({ site: ALL, officer: ALL, cash: ALL, status: ALL });
  const [q, setQ] = useState('');
  const [data, setData] = useState(null);
  const [officers, setOfficers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [denied, setDenied] = useState(false);
  const [open, setOpen] = useState(null);
  const setFilter = (key, value) => setFilters(f => ({ ...f, [key]: value }));

  const load = useCallback(async () => {
    if (from > to) return;
    setLoading(true);
    try {
      setData(await pcApi.entries({ date_from: from, date_to: to, ...(filters.site !== ALL ? { site_ids: filters.site } : {}),
        ...(filters.officer !== ALL ? { officer_id: filters.officer } : {}), ...(filters.cash !== ALL ? { is_cash: filters.cash === 'cash' } : {}),
        ...(filters.status !== ALL ? { checked_status: filters.status } : {}) }));
    } catch (e) { if (e.response?.status === 403) setDenied(true); else toast.error(errText(e, 'PC entries load nahi hui')); }
    finally { setLoading(false); }
  }, [from, to, filters]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { pcApi.officers({ include_inactive: true }).then(d => setOfficers(d.officers || [])).catch(() => {}); }, []);

  // Checking ki khidki se aaye to wahi entry khul jati hai.
  const wanted = params.get('open');
  useEffect(() => {
    if (!wanted) return;
    pcApi.entry(wanted).then(d => setOpen(d.entry)).catch(e => toast.error(errText(e, 'PC entry nahi mili')));
  }, [wanted]);
  const close = () => { setOpen(null); if (wanted) setParams({}, { replace: true }); };

  const rows = useMemo(() => {
    const word = q.trim().toLowerCase();
    const list = data?.entries || [];
    return word ? list.filter(e => [e.pc_no, e.officer_name, e.site_name, e.given_by, e.remarks].some(v => String(v || '').toLowerCase().includes(word))) : list;
  }, [data, q]);
  const rights = data?.rights || {};
  const totals = data?.totals || {};

  return (
    <PcShell testId="pc-page" title="PC Entries" subtitle="Site-wise PC. Sirf owner aur PC ka haq rakhne wale log yeh dekh sakte hain."
      actions={<>
        <Button variant="outline" onClick={() => navigate('/pc/officers')} data-testid="pc-goto-officers"><Users className="mr-2 h-4 w-4" />Govt Officers</Button>
        <Button variant="outline" onClick={() => navigate('/pc/reports')} data-testid="pc-goto-reports"><BarChart3 className="mr-2 h-4 w-4" />PC Reports</Button>
        <Button onClick={() => navigate('/pc/new')} data-access-permission={PC.create} className="rounded-full bg-teal-700 text-white hover:bg-teal-800" data-testid="pc-new-btn"><Plus className="mr-2 h-4 w-4" />New PC</Button>
      </>}>
      {denied ? <NoPcRight /> : <>
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <SumTile label="PC total" value={formatCurrency(totals.total || 0)} tone="teal" sub={`${from} se ${to}`} testId="pc-total" />
          <SumTile label="Cash" value={formatCurrency(totals.cash || 0)} tone="green" testId="pc-total-cash" />
          <SumTile label="Cash nahi" value={formatCurrency(totals.non_cash || 0)} testId="pc-total-noncash" />
          <SumTile label="Entries" value={totals.entries ?? '—'} sub={totals.rejected ? `${totals.rejected} reject (total me nahi)` : undefined} testId="pc-total-entries" />
        </div>

        <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="pc-filters">
          <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="pc-period" />
          <div className="flex flex-wrap items-center gap-2">
            <Pick testId="pc-filter-site" value={filters.site} onChange={v => setFilter('site', v)} options={[[ALL, 'Sab sites'], ...(sites || []).map(s => [s.id, siteLabel(s)])]} />
            <Pick testId="pc-filter-officer" value={filters.officer} onChange={v => setFilter('officer', v)} options={[[ALL, 'Sab officers'], ...officers.map(o => [o.id, o.name])]} />
            <Pick testId="pc-filter-cash" width="w-full sm:w-36" value={filters.cash} onChange={v => setFilter('cash', v)} options={[[ALL, 'Cash + Cash nahi'], ['cash', 'Cash'], ['noncash', 'Cash nahi']]} />
            <Pick testId="pc-filter-status" width="w-full sm:w-36" value={filters.status} onChange={v => setFilter('status', v)}
              options={[[ALL, 'Har status'], ['unchecked', 'Unchecked'], ['checked', 'Checked'], ['flagged', '2nd Opinion'], ['rejected', 'Rejected']]} />
            <div className="relative min-w-[200px] flex-1">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input value={q} onChange={e => setQ(e.target.value)} placeholder="PC no, officer, site, given by, remarks..." data-testid="pc-search"
                className="h-10 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm outline-none focus:border-teal-500" />
            </div>
          </div>
        </div>

        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
          {loading ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
            <table className="w-full min-w-[1080px] text-sm" data-testid="pc-table">
              <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
                <tr>{['Date', 'PC No', 'Site', 'Officer', 'Amount', 'Cash', 'Given by', 'Remarks', 'Checking', 'Kisne bhari'].map((h, i) => <th key={h} className={`px-4 py-3 ${i === 4 ? 'text-right' : ''}`}>{h}</th>)}</tr>
              </thead>
              <tbody>
                {rows.map(entry => <Row key={entry.id} entry={entry} onOpen={setOpen} />)}
                {!rows.length && <tr><td colSpan={10} className="px-4 py-12 text-center text-slate-500" data-testid="pc-empty">Is period me koi PC entry nahi.{rights.create ? ' "New PC" se pehli entry banaiye.' : ''}</td></tr>}
              </tbody>
            </table>
          )}
        </div>
        <p className="text-xs text-slate-500">Row par tap kijiye: poori detail, Check (pass / reject / flag), Badlo aur Reverse wahin milte hain. Delete nahi hota; galti Reverse se theek hoti hai.</p>
      </>}
      {open && <PcEntryDialog entry={open} isMine={isMyEntry(open, user)} onClose={close} onChanged={() => { close(); load(); }} />}
    </PcShell>
  );
}
