import React, { useCallback, useEffect, useState } from 'react';
import { Download, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { formatCurrency } from '../../services/api';
import { Button } from '../ui/button';
import { SumTile } from '../budget/budgetKit';
import { exportScreenExcel } from '../../utils/screenExcel';
import { errText, fieldClass, lrApi } from './lrKit';
import { ContractorReportTable, partsSheet, reportSheet } from './ContractorReportTable';
import { todayIST } from '../../utils/istDate';

const thisMonth = () => todayIST().slice(0, 7);
const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 });

// Contractor Haazri Report: one month, one row per contractor and site.
export const ContractorReport = ({ sites, contractors }) => {
  const [month, setMonth] = useState(thisMonth);
  const [f, setF] = useState({ site: '', party: '' });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const load = useCallback(async () => {
    if (!/^\d{4}-\d{2}$/.test(month)) return;
    setLoading(true);
    try { setData(await lrApi.report({ month, ...(f.site ? { site_ids: f.site } : {}), ...(f.party ? { party_id: f.party } : {}) })); }
    catch (e) { setData(null); toast.error(errText(e, 'Report load nahi hui')); }
    finally { setLoading(false); }
  }, [month, f]);
  useEffect(() => { load(); }, [load]);
  const t = data?.totals || {};
  const download = () => exportScreenExcel(`Contractor_haazri_${month}`, [{ name: month, rows: reportSheet(data) }, ...(data?.rows?.some(r => r.parts?.length) ? [{ name: 'Hisse', rows: partsSheet(data) }] : [])])
    .catch(() => toast.error('Excel nahi bani'));
  return (
    <div className="space-y-4" data-testid="lr-report">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <SumTile label="Contractor · site" value={t.rows ?? '—'} sub={`${t.contractors || 0} contractor, ${t.sites || 0} site`} testId="lr-report-tile-rows" />
        <SumTile label="Haazri (log-din)" value={qty(t.headcount)} tone="amber" sub={`${qty(t.man_days)} man-din${t.overtime ? ` · ${qty(t.overtime)} OT` : ''}`} testId="lr-report-tile-heads" />
        <SumTile label="Bill bana" value={formatCurrency(t.billed || 0)} tone="green" testId="lr-report-tile-billed" />
        <SumTile label="Bill baaki" value={formatCurrency(t.unbilled || 0)} tone={t.unbilled > 0 ? 'red' : undefined} sub={`${t.unbilled_entries || 0} entry ka bill banana hai`} testId="lr-report-tile-unbilled" />
      </div>
      <div className="grid grid-cols-1 items-end gap-2 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-4" data-testid="lr-report-filters">
        <label className="text-xs font-bold text-slate-600">Mahina<input type="month" className={fieldClass} value={month} onChange={e => setMonth(e.target.value)} data-testid="lr-report-month" /></label>
        <label className="text-xs font-bold text-slate-600">Site<select className={fieldClass} value={f.site} onChange={e => setF({ ...f, site: e.target.value })} data-testid="lr-report-site">
          <option value="">Sab sites</option>{sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
        <label className="text-xs font-bold text-slate-600">Contractor<select className={fieldClass} value={f.party} onChange={e => setF({ ...f, party: e.target.value })} data-testid="lr-report-party">
          <option value="">Sab contractor</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
        <Button variant="outline" onClick={download} disabled={!data?.rows?.length} data-testid="lr-report-excel" className="h-10 rounded-lg"><Download className="mr-2 h-4 w-4" />Excel</Button>
      </div>
      <p className="text-xs text-slate-500" data-testid="lr-report-note">Din = jis din entry bhari. Haazri = poora + aadha din ke log (overtime alag). Cancel entries jod me nahi. Rakam kharcha nahi: kharcha payment par.</p>
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
        {loading ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : <ContractorReportTable data={data} />}
      </div>
    </div>
  );
};
