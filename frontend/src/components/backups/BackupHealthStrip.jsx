import React from 'react';
import { CalendarClock, CheckCircle2, Cloud, HardDrive, History, ShieldAlert, ShieldCheck, ShieldX } from 'lucide-react';
import { ago, fmtBytes, fmtCount, fmtWhen } from './backupFormat';

const STATUS = {
  protected: { icon: ShieldCheck, label: 'Protected', tone: 'border-emerald-200 bg-emerald-50/80 text-emerald-900', dot: 'bg-emerald-500' },
  no_backup: { icon: ShieldAlert, label: 'No backup yet', tone: 'border-amber-200 bg-amber-50/80 text-amber-900', dot: 'bg-amber-500' },
  first_run: { icon: ShieldCheck, label: 'Safe · waiting for first nightly copy', tone: 'border-sky-200 bg-sky-50/80 text-sky-900', dot: 'bg-sky-500' },
  attention: { icon: ShieldAlert, label: 'Needs attention', tone: 'border-amber-200 bg-amber-50/80 text-amber-900', dot: 'bg-amber-500' },
  setup_required: { icon: ShieldX, label: 'Setup required', tone: 'border-rose-200 bg-rose-50/80 text-rose-900', dot: 'bg-rose-500' },
};

const Tile = ({ id, icon: Icon, label, value, sub, ok }) => (
  <div data-testid={`backup-health-${id}`} className="min-w-0 rounded-xl border border-slate-200/80 bg-white px-4 py-4 shadow-[0_1px_2px_rgba(15,23,42,0.04),0_8px_20px_rgba(15,23,42,0.04)]">
    <div className="flex items-center justify-between gap-2">
      <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
      <Icon className={`h-4 w-4 shrink-0 ${ok === false ? 'text-amber-500' : 'text-teal-600'}`} />
    </div>
    <p className="mt-2 break-words text-base font-extrabold tracking-tight text-slate-900" data-testid={`backup-health-${id}-value`}>{value}</p>
    {sub && <p className="mt-1 break-words text-xs text-slate-500">{sub}</p>}
  </div>
);

const Copy = ({ id, icon: Icon, label, ok }) => (
  <span data-testid={`backup-copy-${id}`} className={`inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-[11px] font-semibold ${ok ? 'border-emerald-200 bg-emerald-50 text-emerald-800' : 'border-slate-200 bg-slate-50 text-slate-500'}`}>
    <Icon className="h-3 w-3" />{label} {ok ? '✓' : '—'}
  </span>
);

export const BackupHealthStrip = ({ health }) => {
  const status = STATUS[health.status] || STATUS.attention;
  const Icon = status.icon;
  const last = health.last_backup;
  const check = health.last_check;
  return (
    <section className="space-y-4" data-testid="backup-health-strip">
      <div role="status" data-testid="backup-protection-status" className={`flex items-start gap-3 rounded-2xl border px-4 py-4 ${status.tone}`}>
        <Icon className="mt-0.5 h-5 w-5 shrink-0" />
        <div className="min-w-0">
          <p className="flex items-center gap-2 text-sm font-extrabold" data-testid="backup-status-label">
            <span className={`h-2 w-2 rounded-full ${status.dot} animate-pulse`} />{status.label}
          </p>
          <p className="mt-1 text-sm" data-testid="backup-status-message">{health.message}</p>
        </div>
      </div>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Tile id="daily" icon={CalendarClock} label="Automatic daily backup" ok={health.automated_daily_backup}
          value={health.automated_daily_backup ? 'On · 2:00 AM IST' : 'Paused'}
          sub={health.last_daily_backup ? `Last nightly copy ${ago(health.last_daily_backup.created_at)} · next ${fmtWhen(health.next_run_at)}` : `First nightly copy: ${fmtWhen(health.next_run_at)}`} />
        <Tile id="last" icon={History} label="Last backup" ok={!!last}
          value={last ? fmtWhen(last.created_at) : 'No backup yet'}
          sub={last ? `${last.kind_label} · ${fmtCount(last.total_records)} records · ${fmtBytes(last.size_bytes)}` : 'Tap “Back up now” to take the first one'} />
        <div data-testid="backup-health-copies" className="min-w-0 rounded-xl border border-slate-200/80 bg-white px-4 py-4 shadow-[0_1px_2px_rgba(15,23,42,0.04),0_8px_20px_rgba(15,23,42,0.04)]">
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Where the copies are</p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            <Copy id="server" icon={HardDrive} label="On server" ok={health.server_copy_ok} />
            <Copy id="off-server" icon={Cloud} label="Off-server" ok={health.off_server_verified} />
          </div>
          <p className="mt-2 text-xs text-slate-500">Locked (encrypted) · checksum-checked</p>
        </div>
        <Tile id="check" icon={CheckCircle2} label="Last recovery check" ok={check ? check.passed : undefined}
          value={check ? (check.passed ? 'Passed ✓' : 'Failed ✗') : 'Not checked yet'}
          sub={check ? `${fmtWhen(check.checked_at)} · ${fmtCount(check.records)} records opened` : 'Open any backup and tap “Check backup”'} />
      </div>
      <p className="text-xs text-slate-500" data-testid="backup-retention-note">
        Kept: {health.retention}. {fmtCount(health.totals?.backups)} backups · {fmtBytes(health.totals?.size_bytes)} in total.
      </p>
    </section>
  );
};
