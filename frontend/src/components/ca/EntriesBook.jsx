// The In Audit entries, section by section, for a CA: the same lists the Owner sees under "In Audit", without any link into the app.
import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { SumTile } from '../budget/budgetKit';
import { ExportButtons } from '../reports/rangeExportKit';
import { AuditSection } from '../audit/AuditSection';
import { exportAuditBook } from '../audit/auditExport';
import { GROUPS, rupees } from '../audit/auditKit';
import { problem } from './caApi';

export const EntriesBook = ({ source, query, canDownload, siteText }) => {
  const [state, setState] = useState({ data: null, error: '' });
  const [exporting, setExporting] = useState(false);
  useEffect(() => {
    let live = true;
    setState({ data: null, error: '' });
    source.overview(query).then(data => live && setState({ data, error: '' }))
      .catch(async (e) => { const error = await problem(e, 'The entries could not be loaded. Please try again.'); if (live) setState({ data: null, error }); });
    return () => { live = false; };
  }, [source, query]);

  const download = async (format) => {
    setExporting(true);
    try { await exportAuditBook(format, await source.exportCopy(query), siteText); toast.success('Entries downloaded'); }
    catch (e) { toast.error(await problem(e, 'Download failed')); } finally { setExporting(false); }
  };

  const { data, error } = state;
  if (error) return <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="ca-entries-error">{error}</p>;
  if (!data) return <p className="flex items-center gap-2 py-12 text-sm text-slate-500" data-testid="ca-entries-loading"><Loader2 className="h-4 w-4 animate-spin" />Opening the entries…</p>;
  const s = data.summary;
  return (
    <section className="space-y-4" data-testid="ca-entries">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <p className="max-w-2xl text-sm text-slate-600">Every entry behind the reports, section by section. Open a section to search its entries.</p>
        {canDownload && <ExportButtons testId="ca-entries-export" disabled={exporting} onExport={download} />}
      </div>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4" data-testid="ca-entries-summary">
        <SumTile label="Money paid" value={rupees(s.paid)} tone="teal" sub={`Bank ${rupees(s.paid_bank)} · Cash ${rupees(s.paid_cash)} · Wallet ${rupees(s.paid_wallet)}`} testId="ca-entries-paid" />
        <SumTile label="Money received" value={rupees(s.received)} tone="green" sub={`Govt gross ${rupees(s.govt_gross)} · Govt TDS ${rupees(s.govt_tds)} · GST ${rupees(s.govt_gst)}`} testId="ca-entries-received" />
        <SumTile label="Bills with GST" value={rupees(s.bills)} sub={`${s.bills_count} bills · GST ${rupees(s.bills_gst)}`} testId="ca-entries-bills" />
        <SumTile label="Interest paid from account" value={rupees(s.interest)} testId="ca-entries-interest" />
      </div>
      {GROUPS.map(([group, label]) => {
        const list = data.sections.filter(x => x.group === group);
        if (!list.length) return null;
        return (
          <div key={group} className="space-y-3" data-testid={`ca-entries-group-${group}`}>
            <p className="pt-2 text-xs font-extrabold uppercase tracking-[0.16em] text-slate-500">{label}</p>
            {list.map(x => <AuditSection key={`${x.key}-${data.generated_at}`} section={x} part="in" query={query} api={source} links={false} />)}
          </div>
        );
      })}
      <p className="text-xs text-slate-500" data-testid="ca-entries-basis">{data.basis}</p>
    </section>
  );
};
