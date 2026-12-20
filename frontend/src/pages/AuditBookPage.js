import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { ArrowRightLeft, BookOpenCheck, ListChecks, Loader2, Share2 } from 'lucide-react';
import { toast } from 'sonner';
import { useSite, siteLabel } from '../context/SiteContext';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { BudgetPeriod, SumTile } from '../components/budget/budgetKit';
import { ExportButtons, RANGE_PRESETS, presetRange } from '../components/reports/rangeExportKit';
import { AuditSection } from '../components/audit/AuditSection';
import { exportAuditBook } from '../components/audit/auditExport';
import { AUDIT, auditApi, AuditShell, BankSeal, errText, GROUPS, NoAuditRight, rupees } from '../components/audit/auditKit';
import { appSource } from '../components/ca/caApi';
import { MasterBook } from '../components/ca/MasterBook';
import { TallyPanel } from '../components/ca/TallyPanel';
import { SharePanel } from '../components/ca/SharePanel';
import { Droplet } from '../components/ui/droplet';

const TABS = [['in', 'In Audit'], ['out', 'Left out']];
// The last view is for the Owner and the Super Admin only.
const VIEWS = [['entries', 'Audit entries', ListChecks], ['book', 'CA Master Book', BookOpenCheck], ['tally', 'Tally', ArrowRightLeft], ['share', 'Share with CA', Share2]];

export default function AuditBookPage() {
  const { sites } = useSite();
  const [params, setParams] = useSearchParams();
  const [[from, to], setRange] = useState(() => presetRange(RANGE_PRESETS.find(p => p.key === 'year')));
  const [siteIds, setSiteIds] = useState([]);
  const [part, setPart] = useState('in');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [denied, setDenied] = useState(false);
  const [exporting, setExporting] = useState(false);

  const query = useMemo(() => ({ date_from: from, date_to: to, ...(siteIds.length ? { site_ids: siteIds.join(',') } : {}) }), [from, to, siteIds]);
  const load = useCallback(async () => {
    if (!from || !to || from > to) return;
    setLoading(true);
    try { setData(await auditApi.overview(query)); }
    catch (e) { setData(null); if (e.response?.status === 403) setDenied(true); else toast.error(errText(e, 'Audit could not be loaded')); }
    finally { setLoading(false); }
  }, [query, from, to]);
  useEffect(() => { load(); }, [load]);

  const download = async format => {
    setExporting(true);
    try {
      const names = siteIds.length ? (sites || []).filter(s => siteIds.includes(s.id)).map(siteLabel).join(', ') : 'All sites';
      await exportAuditBook(format, await auditApi.exportCopy(query), names);
      toast.success('Audit (CA) downloaded');
    } catch (e) { toast.error(errText(e, 'Download failed')); }
    finally { setExporting(false); }
  };

  const rights = data?.rights || {};
  const leftOut = Boolean(rights.left_out);
  const views = VIEWS.filter(([key]) => key !== 'share' || leftOut);
  const view = views.some(([key]) => key === params.get('view')) ? params.get('view') : 'entries';
  const siteOptions = useMemo(() => (sites || []).map(x => ({ value: x.id, label: siteLabel(x) })), [sites]);
  const shown = leftOut ? part : 'in';
  const s = data?.summary || {};
  const sections = (data?.sections || []).filter(x => (shown === 'in' ? x.group !== 'left_only' : true));

  return (
    <AuditShell actions={view === 'entries' && rights.export && <div data-access-permission={AUDIT.export}><ExportButtons testId="audit-export" disabled={!data || loading || exporting} onExport={download} /></div>}>
      {denied ? <NoAuditRight /> : <>
        <div className="lg-drop-host lg-round lg-gel-drop flex flex-wrap gap-2" role="tablist" data-testid="audit-views">
          {views.map(([key, label, Icon]) => (
            <button key={key} type="button" role="tab" aria-selected={view === key} onClick={() => setParams(key === 'entries' ? {} : { view: key }, { replace: true })} data-testid={`audit-view-${key}`} data-drop-on={view === key ? 'true' : undefined}
              className={`flex items-center gap-2 rounded-full border px-4 py-2.5 text-sm font-bold transition-colors ${view === key ? 'border-transparent text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-teal-500'}`}>
              <Icon className="h-4 w-4" />{label}
            </button>
          ))}<Droplet active={view} testId="audit-views-droplet" />
        </div>

        {view !== 'share' && <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="audit-filters">
          <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="audit-period" />
          <div className="flex flex-wrap items-center gap-3">
            <div className="w-full sm:w-72" data-testid="audit-site-filter">
              <MultiSelectDropdown options={siteOptions} selected={siteIds} onChange={setSiteIds} placeholder="All sites" allLabel="All sites" data-testid="audit-sites" />
            </div>
            {leftOut && view === 'entries' && (
              <div className="lg-drop-host lg-round lg-gel-drop flex gap-2" data-testid="audit-tabs" style={{ '--drop-fill': shown === 'out' ? '217,119,6' : '15,23,42' }}>
                {TABS.map(([key, label]) => (
                  <button key={key} type="button" onClick={() => setPart(key)} aria-pressed={shown === key} data-testid={`audit-tab-${key}`} data-drop-on={shown === key ? 'true' : undefined}
                    className={`rounded-full border px-4 py-2 text-sm font-bold transition-colors ${shown === key ? 'border-transparent text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-teal-500'}`}>{label}</button>
                ))}<Droplet active={shown} testId="audit-tabs-droplet" />
              </div>
            )}
          </div>
        </div>}

        {loading || !data ? <div className="flex justify-center py-16"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : view !== 'entries' ? <>
          {view === 'book' && <MasterBook source={appSource} query={query} canDownload={rights.export} />}
          {view === 'tally' && <TallyPanel source={appSource} query={query} canDownload={rights.export} canEdit={rights.export} />}
          {view === 'share' && <SharePanel sites={siteOptions} defaults={{ date_from: from, date_to: to }} />}
        </> : <>
          {shown === 'in' ? (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3" data-testid="audit-summary">
              <SumTile label="Money paid (in Audit)" value={rupees(s.paid)} tone="teal" sub={`Bank ${rupees(s.paid_bank)} · Cash ${rupees(s.paid_cash)} · Wallet ${rupees(s.paid_wallet)}`} testId="audit-paid" />
              <SumTile label="Money received (in Audit)" value={rupees(s.received)} tone="green" sub={`Govt gross ${rupees(s.govt_gross)} · Govt TDS ${rupees(s.govt_tds)} · GST ${rupees(s.govt_gst)} · Retention ${rupees(s.govt_retention)}`} testId="audit-received" />
              <SumTile label="Bills with GST" value={rupees(s.bills)} sub={`${s.bills_count} bills · GST ${rupees(s.bills_gst)}`} testId="audit-bills" />
              <SumTile label="Interest paid from account" value={rupees(s.interest)} testId="audit-interest" />
              <BankSeal check={data.bank_check} leftOut={leftOut} />
            </div>
          ) : (
            <p className="rounded-2xl border border-amber-300 bg-amber-50 px-5 py-3 text-sm font-semibold text-amber-900" data-testid="audit-left-out-note">
              Left out of Audit, section by section. Only the Owner and the Super Admin see this list. It is never printed in the PDF or Excel.
            </p>
          )}

          {GROUPS.map(([group, label]) => {
            const list = sections.filter(x => x.group === group);
            if (!list.length) return null;
            return (
              <div key={group} className="space-y-3" data-testid={`audit-group-${group}`}>
                <p className="pt-2 text-xs font-extrabold uppercase tracking-[0.16em] text-slate-500">{label}</p>
                {list.map(x => <AuditSection key={`${x.key}-${shown}-${data.generated_at}`} section={x} part={shown} query={query} />)}
              </div>
            );
          })}
          <p className="text-xs text-slate-500" data-testid="audit-basis">{data.basis}</p>
        </>}
      </>}
    </AuditShell>
  );
}
