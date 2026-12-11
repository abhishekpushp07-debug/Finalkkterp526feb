import React, { useEffect, useState } from 'react';
import { ChevronRight, Download, Loader2, ScanSearch, ShieldAlert, ShieldCheck, X } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { downloadFile, errorMessage } from '../../services/fileDownload';
import { formatReportMoney as money } from '../../services/reportMoney';
import { ScopedControl } from '../access/ScopedControl';
import { fmtWhen } from '../backups/backupFormat';
import { FullscreenToggle } from '../ui/fullscreen-toggle';
import { useDrillPage } from '../../hooks/useDrillPage';
import { DrillBack, DrillStyleSwitch, drillPageProps } from '../DrillPageParts';
import { remember, remembered, visitKey } from '../../services/visitMemo';

const GROUPS = [
  ['cost', 'Cost side', 'text-rose-700'], ['transfer', 'Site transfers', 'text-sky-700'],
  ['income', 'Income side', 'text-emerald-700'], ['info', 'For information (not in Status)', 'text-slate-600'],
];

const Seal = ({ line }) => {
  if (line.difference === null || line.difference === undefined) return <span className="text-[11px] font-semibold text-slate-400">No entry list</span>;
  return line.matches
    ? <span className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[11px] font-bold text-emerald-700"><ShieldCheck className="h-3 w-3" />Matches</span>
    : <span className="inline-flex items-center gap-1 rounded-md border border-rose-200 bg-rose-50 px-1.5 py-0.5 text-[11px] font-bold text-rose-700"><ShieldAlert className="h-3 w-3" />Differs by {money(line.difference)}</span>;
};

const Line = ({ line, onDrill }) => (
  <li>
    <button type="button" onClick={() => onDrill(line.field)} data-testid={`site-trace-line-${line.field}`}
      className="group grid w-full grid-cols-[1fr_auto] items-center gap-x-3 gap-y-1 px-4 py-3 text-left transition-colors duration-150 hover:bg-teal-50/60 sm:grid-cols-[1fr_9rem_9rem_auto_auto]">
      <span className="min-w-0">
        <span className="block text-sm font-bold text-slate-900">{line.label}</span>
        <span className="block text-[11px] text-slate-500">{line.entries} entr{line.entries === 1 ? 'y' : 'ies'}{line.missing_history ? ` · ${line.missing_history} with missing history` : ''}</span>
      </span>
      <span className="text-right sm:order-none"><span className="block text-[10px] uppercase tracking-wider text-slate-400 sm:hidden">Card</span><span className="font-mono text-sm font-bold tabular-nums text-slate-900" data-testid={`site-trace-card-${line.field}`}>{money(line.card_value)}</span></span>
      <span className="hidden text-right font-mono text-sm tabular-nums text-slate-600 sm:block" data-testid={`site-trace-entries-${line.field}`}>{money(line.entries_total)}</span>
      <span className="col-span-1 flex flex-wrap items-center gap-2 sm:col-span-1"><Seal line={line} /><span className="font-mono text-[11px] tabular-nums text-slate-500 sm:hidden">entries {money(line.entries_total)}</span></span>
      <ChevronRight className="hidden h-4 w-4 text-slate-400 transition-transform group-hover:translate-x-0.5 sm:block" />
    </button>
  </li>
);

const Bridge = ({ bridge, i }) => (
  <div className="rounded-xl border border-slate-200 bg-white px-4 py-3" data-testid={`site-trace-bridge-${i}`}>
    <div className="flex flex-wrap items-center justify-between gap-2">
      <p className="text-xs font-extrabold text-slate-800">{bridge.label}</p>
      {bridge.matches ? <span className="text-[11px] font-bold text-emerald-700">✓ Adds up</span> : <span className="text-[11px] font-bold text-rose-700">✗ Off by {money(bridge.difference)}</span>}
    </div>
    <div className="mt-2 space-y-1 font-mono text-xs tabular-nums">
      {bridge.parts.map(p => <div key={p.label} className="flex justify-between gap-3 text-slate-600"><span className="font-sans">{p.value < 0 ? '−' : '+'} {p.label}</span><span>{money(Math.abs(p.value))}</span></div>)}
      <div className="flex justify-between gap-3 border-t border-slate-200 pt-1 font-bold text-slate-900"><span className="font-sans">= Worked out · card shows</span><span>{money(bridge.worked_out)} · {money(bridge.card_value)}</span></div>
    </div>
  </div>
);

const Head = ({ trace, siteName, onClose, page }) => (
  <div className="flex-shrink-0 bg-gradient-to-r from-teal-700 to-cyan-700 px-5 pb-4 pt-5 text-white">
    <div className="flex items-start justify-between gap-3">
      <DrillBack page={page} onClose={onClose} testId="site-trace-back-btn" />
      <div className="min-w-0 flex-1">
        <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-teal-100"><ScanSearch className="h-3.5 w-3.5" />Site trace</p>
        <p className="mt-1 truncate text-lg font-black" data-testid="site-trace-title">{trace?.site.name || siteName}</p>
        {trace && <p className="text-xs text-teal-50">{trace.period.from} → {trace.period.to} · every number next to the entries behind it</p>}
      </div>
      <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><DrillStyleSwitch area="status" page={page} testId="site-trace-style-btn" /><FullscreenToggle tone="light" testId="site-trace-fullscreen-1" /><button type="button" onClick={onClose} aria-label="Close trace" data-testid="site-trace-close-btn" className="drill-x rounded-xl bg-white/15 p-2 hover:bg-white/25"><X className="h-5 w-5" /></button></div>
    </div>
    {trace && <div className="mt-3 flex flex-wrap items-center gap-2">
      <span className="rounded-lg bg-white/15 px-3 py-1.5 text-sm font-black" data-testid="site-trace-status">Status {money(trace.status_value)}</span>
      <span className={`inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-bold ${trace.all_match ? 'bg-emerald-400/25 text-emerald-50' : 'bg-rose-500/30 text-rose-50'}`} data-testid="site-trace-all-match">
        {trace.all_match ? <ShieldCheck className="h-3.5 w-3.5" /> : <ShieldAlert className="h-3.5 w-3.5" />}{trace.all_match ? 'Every line matches its entries' : 'Some lines differ — see red'}
      </span>
    </div>}
  </div>
);

export const SiteCardTracePanel = ({ siteId, siteName, period, onClose, onDrill }) => {
  const params = { ...(siteId ? { site_id: siteId } : {}), ...(period?.from ? { date_from: period.from } : {}), ...(period?.to ? { date_to: period.to } : {}) };
  const key = JSON.stringify(params);
  const [trace, setTrace] = useState(() => remembered(visitKey('site-trace', key)) || null);
  const [busy, setBusy] = useState(false);
  const page = useDrillPage('status', onClose);
  useEffect(() => {
    const memo = visitKey('site-trace', key);
    setTrace(remembered(memo) || null);
    api.get('/api/simple-reports/company/site-trace', { params: JSON.parse(key), timeout: 180000 }).then(r => { remember(memo, r.data); setTrace(r.data); })
      .catch(async e => { toast.error(await errorMessage(e, 'Trace could not be loaded')); onClose(); });
  }, [key, onClose]);
  const exportPack = async () => {
    setBusy(true);
    try { await downloadFile('/api/simple-reports/company/site-trace/excel', params, 'Site_Trace.xlsx'); toast.success('Trace pack downloaded'); }
    catch (e) { toast.error(await errorMessage(e, 'Trace pack could not be made')); } finally { setBusy(false); }
  };
  return (
    <div className="fixed inset-0 z-[10000] flex items-end justify-center bg-slate-900/60 backdrop-blur-sm sm:items-center sm:p-4" onClick={onClose} data-testid="site-card-trace-overlay">
      <div data-fs-panel="" {...drillPageProps(page)} role="dialog" aria-modal="true" aria-label="Site trace" onClick={e => e.stopPropagation()} data-testid="site-card-trace-panel"
        className="flex max-h-[92vh] w-full max-w-3xl flex-col overflow-hidden rounded-t-3xl bg-slate-50 shadow-2xl sm:rounded-3xl">
        <Head trace={trace} siteName={siteName} onClose={onClose} page={page} />
        <div className="flex-1 space-y-5 overflow-y-auto p-4 sm:p-5">
          {!trace && <p className="flex items-center gap-2 py-10 text-sm text-slate-500" data-testid="site-trace-loading"><Loader2 className="h-4 w-4 animate-spin" />Adding up every entry behind this card…</p>}
          {trace && <>
            <div className="hidden grid-cols-[1fr_9rem_9rem_auto_auto] gap-3 px-4 text-[10px] font-extrabold uppercase tracking-wider text-teal-800 sm:grid">
              <span>Line · tap to see entries</span><span className="text-right">Card value</span><span className="text-right">Sum of entries</span><span>Result</span><span className="w-4" />
            </div>
            {GROUPS.map(([group, title, tone]) => {
              const lines = trace.lines.filter(l => l.group === group);
              if (!lines.length) return null;
              return (
                <section key={group} className="overflow-hidden rounded-2xl border border-slate-200 bg-white" data-testid={`site-trace-group-${group}`}>
                  <p className={`border-b border-slate-100 bg-slate-50/80 px-4 py-2 text-[11px] font-extrabold uppercase tracking-wider ${tone}`}>{title}</p>
                  <ul className="divide-y divide-slate-100">{lines.map(l => <Line key={l.field} line={l} onDrill={onDrill} />)}</ul>
                </section>
              );
            })}
            <section className="space-y-2">
              <h3 className="text-sm font-extrabold text-slate-900">How the card adds up</h3>
              {trace.bridges.map((b, i) => <Bridge key={b.label} bridge={b} i={i} />)}
            </section>
          </>}
        </div>
        {trace && <div className="flex flex-shrink-0 flex-wrap items-center justify-between gap-2 border-t border-slate-200 bg-white px-5 py-3">
          <p className="text-[11px] text-slate-500">Checked {fmtWhen(trace.checked_at)}</p>
          <ScopedControl as="button" resource="reports.dashboard" action="export" type="button" onClick={exportPack} disabled={busy} data-testid="site-trace-download-excel-btn"
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-teal-600 to-cyan-600 px-4 py-2 text-sm font-bold text-white shadow-[0_6px_16px_rgba(13,148,136,0.3)] disabled:opacity-60">
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}Download trace pack (Excel)
          </ScopedControl>
        </div>}
      </div>
    </div>
  );
};
