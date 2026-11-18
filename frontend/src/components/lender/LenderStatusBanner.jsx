import React from 'react';
import { AlertTriangle, CheckCircle2, Clock, Download, Loader2, RefreshCw } from 'lucide-react';
import { ScopedControl } from '../access/ScopedControl';
import { fmtWhen } from '../backups/backupFormat';

const Remake = ({ busy, onRegenerate, label }) => (
  <ScopedControl as="button" resource="finance.loan" action="edit" type="button" onClick={onRegenerate} disabled={busy} data-testid="lender-regenerate-btn"
    className="inline-flex items-center gap-1.5 rounded-lg border border-black/15 bg-white/70 px-3 py-1.5 text-xs font-bold transition-colors hover:bg-white disabled:opacity-60">
    {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />}{label}
  </ScopedControl>
);

export const LenderStatusBanner = ({ data, schedule, fullCompany, busy, onRegenerate, onAsMade }) => {
  const saved = data.saved;
  let tone = 'border-emerald-200 bg-emerald-50 text-emerald-900', Icon = CheckCircle2, title, text, action = null;
  if (data.in_progress) {
    tone = 'border-amber-200 bg-amber-50 text-amber-900'; Icon = Clock;
    title = 'This month is still running';
    text = `Figures are up to today. ${schedule}.`;
  } else if (!fullCompany) {
    tone = 'border-sky-200 bg-sky-50 text-sky-900'; Icon = CheckCircle2;
    title = 'Live figures for your sites';
    text = `${schedule}. This view always shows today’s figures for the loans of your sites.`;
  } else if (saved && saved.changed_since) {
    tone = 'border-rose-200 bg-rose-50 text-rose-900'; Icon = AlertTriangle;
    title = 'Entries changed after this statement was made';
    text = `Made ${saved.mode === 'auto' ? 'automatically' : `by ${saved.by}`} on ${fmtWhen(saved.generated_at)} (v${saved.version}). Downloads below show today’s figures.`;
    action = <div className="flex flex-wrap gap-2">
      {data.can_regenerate && <Remake busy={busy} onRegenerate={onRegenerate} label="Re-make with latest entries" />}
      <ScopedControl as="button" resource="finance.loan" action="export" type="button" onClick={onAsMade} data-testid="lender-as-made-btn"
        className="inline-flex items-center gap-1.5 rounded-lg border border-black/15 bg-white/70 px-3 py-1.5 text-xs font-bold hover:bg-white"><Download className="h-3.5 w-3.5" />PDF as made</ScopedControl>
    </div>;
  } else if (saved) {
    title = 'Up to date ✓';
    text = `Made ${saved.mode === 'auto' ? 'automatically on the 1st' : `by ${saved.by}`} · ${fmtWhen(saved.generated_at)} · v${saved.version}${saved.off_server ? ' · copy saved off-server' : ''}.`;
  } else {
    tone = 'border-sky-200 bg-sky-50 text-sky-900'; Icon = Clock;
    title = 'Not saved yet';
    text = `${schedule}. You can still view and download this month’s figures now.`;
    action = data.can_regenerate && data.loans.length > 0 ? <Remake busy={busy} onRegenerate={onRegenerate} label="Make & save now" /> : null;
  }
  return (
    <div role="status" data-testid="lender-statement-status-banner" data-state={data.in_progress ? 'running' : !fullCompany ? 'site_live' : saved?.changed_since ? 'stale' : saved ? 'up_to_date' : 'not_saved'}
      className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border px-4 py-3 ${tone}`}>
      <div className="flex min-w-0 items-start gap-3">
        <Icon className="mt-0.5 h-5 w-5 shrink-0" />
        <div className="min-w-0"><p className="text-sm font-extrabold">{title}</p><p className="text-xs">{text}</p></div>
      </div>
      {action}
    </div>
  );
};
