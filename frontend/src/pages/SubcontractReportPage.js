import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { HardHat, Loader2 } from 'lucide-react';
import { useSite } from '../context/SiteContext';
import { todayIST } from '../utils/istDate';
import { ExportButtons } from '../components/reports/rangeExportKit';
import { ReportShell } from '../components/ReportShell.jsx';
import { PALETTE } from '../components/Theme.jsx';
import { ScReportFilters } from '../components/labour/subcontract/report/ScReportFilters';
import { ScReportTiles } from '../components/labour/subcontract/report/ScReportTiles';
import { ContractorSegment } from '../components/labour/subcontract/report/ContractorSegment';
import { exportScReport, loadScReport, shownContractors } from '../components/labour/subcontract/report/scReportKit';

const Box = ({ children, testId }) => <div className="rounded-2xl border border-dashed border-slate-300 bg-white/70 px-4 py-12 text-center text-sm text-slate-500" data-testid={testId}>{children}</div>;
const csv = (key, list) => (list.length ? { [key]: list.join(',') } : {});

// S7: every contractor's thekas on one screen (kimat, kaam %, haazri, bill, katauti, retention, baaki) + the contractor's ledger paid / balance.
export default function SubcontractReportPage() {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [params] = useSearchParams();
  const [[from, to], setRange] = useState(() => ['', todayIST()]);
  const [pick, setPick] = useState(() => ({ sites: params.get('site') ? [params.get('site')] : [], parties: params.get('party') ? [params.get('party')] : [], works: [], status: 'all' }));
  const [view, setView] = useState({ q: '', retention: false, unbilled: false, sort: 'name' });
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState({});

  const load = useCallback(async () => {
    if (!to || (from && from > to)) return;
    setLoading(true);
    try {
      setData(await loadScReport({ ...(from ? { date_from: from } : {}), date_to: to, ...csv('site_ids', pick.sites), ...csv('party_ids', pick.parties), ...csv('work_ids', pick.works),
        ...(pick.status !== 'all' ? { status: pick.status } : {}) }));
      setError(null);
    } catch (e) { setData(null); setError({ text: e.response?.data?.detail || 'Subcontract Report load nahi hui', denied: e.response?.status === 403 }); }
    finally { setLoading(false); }
  }, [from, to, pick]);
  useEffect(() => { load(); }, [load]);

  const contractors = useMemo(() => (data ? shownContractors(data, view) : []), [data, view]);
  const isOpen = c => open[c.party_id] ?? contractors.length <= 3;
  const setAll = value => setOpen(Object.fromEntries(contractors.map(c => [c.party_id, value])));
  const period = data?.period || { from, to };
  const label = period.from ? `${period.from} to ${period.to}` : `Shuru se ${period.to} tak`;
  return (
    <ReportShell inset wide title="Subcontract Report" subtitle="Har subcontractor ke subcontracts: kimat, kaam, bill, katauti, retention, baaki · subcontractor ka paid aur balance" palette={PALETTE[3]}
      breadcrumbs={['Reports', 'Subcontract Report']} testId="sc-report" icon={HardHat} onBack={() => navigate(params.get('from') === 'lr' ? '/labour-register?tab=subcontract' : '/reports')}
      actions={<ExportButtons testId="sc-report-export" disabled={loading || !contractors.length} onExport={format => exportScReport(format, contractors, label, data?.basis)} />}>
      {!error?.denied && <ScReportFilters sites={sites} options={data?.options} from={from} to={to} onRange={(a, b) => setRange([a, b])} pick={pick} setPick={setPick} view={view} setView={setView} />}
      {loading && !data ? <Box testId="sc-report-loading"><Loader2 className="mx-auto h-6 w-6 animate-spin" /></Box>
        : error ? <Box testId="sc-report-error">{error.text}</Box>
        : <>
          <ScReportTiles contractors={contractors} period={period} />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-slate-500" data-testid="sc-report-count">{contractors.length} subcontractor · {contractors.reduce((n, c) => n + c.thekas.length, 0)} subcontracts{loading && ' · load ho raha hai...'}</p>
            {contractors.length > 1 && <div className="flex gap-3 text-xs font-bold text-emerald-800">
              <button type="button" className="hover:underline" onClick={() => setAll(true)} data-testid="sc-report-open-all">Sab kholo</button>
              <button type="button" className="hover:underline" onClick={() => setAll(false)} data-testid="sc-report-close-all">Sab band karo</button></div>}
          </div>
          <div className="space-y-3" data-testid="sc-report-list">
            {contractors.map(c => <ContractorSegment key={c.party_id} c={c} ranged={!!period.from} period={period} siteIds={pick.sites} open={isOpen(c)} onToggle={() => setOpen(o => ({ ...o, [c.party_id]: !isOpen(c) }))} />)}
            {!contractors.length && <Box testId="sc-report-empty">In filters me koi subcontract nahi mila.</Box>}
          </div>
          {data?.basis && <p className="text-xs text-slate-500" data-testid="sc-report-basis">{data.basis}</p>}
        </>}
    </ReportShell>
  );
}
