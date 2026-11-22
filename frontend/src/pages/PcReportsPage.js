import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { useSite, siteLabel } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { BudgetPeriod, SumTile } from '../components/budget/budgetKit';
import { ExportButtons, RANGE_PRESETS, presetRange } from '../components/reports/rangeExportKit';
import { GroupView, RegisterView, SummaryView } from '../components/pc/pcReportParts';
import { exportPcReport, pcReportTitle } from '../components/pc/pcReportExport';
import { errText, NoPcRight, PC, pcApi, PcShell } from '../components/pc/pcKit';

const KINDS = ['register', 'site-wise', 'officer-wise', 'summary'];
const HINTS = { register: 'Har entry poori detail ke saath.', 'site-wise': 'Site kholiye → us site ke officers → unki entries.',
  'officer-wise': 'Officer kholiye → site-wise bantwara → entries.', summary: 'Site × mahina, top officers, cash, given by, checking.' };
const ALL = 'all';

export default function PcReportsPage() {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [kind, setKind] = useState('register');
  const [[from, to], setRange] = useState(() => presetRange(RANGE_PRESETS.find(p => p.key === 'year')));
  const [siteIds, setSiteIds] = useState([]);
  const [officer, setOfficer] = useState(ALL);
  const [officers, setOfficers] = useState([]);
  const [canExport, setCanExport] = useState(false);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [denied, setDenied] = useState(false);
  const [exporting, setExporting] = useState(false);

  const query = useCallback(() => ({ date_from: from, date_to: to, ...(siteIds.length ? { site_ids: siteIds.join(',') } : {}), ...(officer !== ALL ? { officer_id: officer } : {}) }), [from, to, siteIds, officer]);
  const load = useCallback(async () => {
    if (from > to) return;
    setLoading(true);
    try { setData(await pcApi.report(kind, query())); }
    catch (e) { setData(null); if (e.response?.status === 403) setDenied(true); else toast.error(errText(e, 'PC report load nahi hui')); }
    finally { setLoading(false); }
  }, [kind, query, from, to]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { pcApi.officers({ include_inactive: true }).then(d => { setOfficers(d.officers || []); setCanExport(Boolean(d.rights?.export)); }).catch(() => {}); }, []);

  const download = async format => {
    setExporting(true);
    try { await exportPcReport(format, kind, await pcApi.report(kind, query(), true)); toast.success(`${pcReportTitle(kind)} download ho gayi`); }
    catch (e) { toast.error(errText(e, 'Download nahi hua')); }
    finally { setExporting(false); }
  };
  const totals = data?.totals || {};
  const ready = data && data.kind === kind;

  return (
    <PcShell testId="pc-reports-page" title="PC Reports" subtitle="Register, Site-wise, Officer-wise aur Summary. Har report me date range, Excel aur PDF."
      actions={<Button variant="outline" onClick={() => navigate('/pc')} data-testid="pc-reports-back"><ArrowLeft className="mr-2 h-4 w-4" />PC list</Button>}>
      {denied ? <NoPcRight /> : <>
        <div className="flex flex-wrap gap-2" data-testid="pc-report-tabs">
          {KINDS.map(k => (
            <button key={k} type="button" onClick={() => setKind(k)} aria-pressed={kind === k} data-testid={`pc-report-tab-${k}`}
              className={`rounded-full border px-4 py-2 text-sm font-bold transition-colors ${kind === k ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-teal-500'}`}>
              {pcReportTitle(k)}
            </button>
          ))}
        </div>

        <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="pc-report-filters">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="pc-report-period" />
            {canExport && <div data-access-permission={PC.export}><ExportButtons testId="pc-report-export" disabled={!ready || exporting || loading} onExport={download} /></div>}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="w-full sm:w-64" data-testid="pc-report-site-filter">
              <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: siteLabel(s) }))} selected={siteIds} onChange={setSiteIds} placeholder="Sab sites" allLabel="Sab sites" data-testid="pc-report-sites" />
            </div>
            <Select value={officer} onValueChange={setOfficer}>
              <SelectTrigger className="h-10 w-full bg-white sm:w-56" data-testid="pc-report-officer"><SelectValue /></SelectTrigger>
              <SelectContent><SelectItem value={ALL}>Sab officers</SelectItem>{officers.map(o => <SelectItem key={o.id} value={o.id}>{o.name}</SelectItem>)}</SelectContent>
            </Select>
            <p className="text-xs text-slate-500">{HINTS[kind]}</p>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <SumTile label="PC total" value={formatCurrency(totals.total || 0)} tone="teal" testId="pc-report-total" />
          <SumTile label="Cash" value={formatCurrency(totals.cash || 0)} tone="green" testId="pc-report-cash" />
          <SumTile label="Cash nahi" value={formatCurrency(totals.non_cash || 0)} testId="pc-report-noncash" />
          <SumTile label="Entries" value={totals.entries ?? '—'} sub={totals.rejected ? `${totals.rejected} reject (total me nahi)` : undefined} testId="pc-report-entries" />
        </div>

        {loading || !ready ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div>
          : kind === 'register' ? <RegisterView data={data} />
            : kind === 'summary' ? <SummaryView data={data} />
              : <GroupView key={kind} data={data} kind={kind} />}
      </>}
    </PcShell>
  );
}
