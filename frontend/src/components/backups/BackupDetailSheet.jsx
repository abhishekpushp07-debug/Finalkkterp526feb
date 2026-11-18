import React, { useEffect, useState } from 'react';
import { ChevronDown, Download, Loader2, RotateCcw, ShieldCheck } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { downloadFile, errorMessage } from '../../services/fileDownload';
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '../ui/sheet';
import { Button } from '../ui/button';
import { KIND_STYLE, fmtBytes, fmtCount, fmtWhen } from './backupFormat';

const Change = ({ value }) => {
  if (!value) return <span className="text-slate-400">0</span>;
  return <span className={`rounded px-1.5 py-0.5 font-bold ${value > 0 ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>{value > 0 ? `+${fmtCount(value)}` : `−${fmtCount(-value)}`}</span>;
};

const ModuleRow = ({ row }) => {
  const [open, setOpen] = useState(false);
  return (
    <>
      <tr className="cursor-pointer hover:bg-slate-50" onClick={() => setOpen(o => !o)} data-testid={`backup-compare-${row.module.toLowerCase().replace(/[^a-z]+/g, '-')}`}>
        <td className="py-2 pl-3 pr-2 font-semibold text-slate-800">
          <span className="flex items-center gap-1"><ChevronDown className={`h-3.5 w-3.5 text-slate-400 transition-transform ${open ? '' : '-rotate-90'}`} />{row.module}</span>
        </td>
        <td className="px-2 text-right tabular-nums">{fmtCount(row.in_backup)}</td>
        <td className="px-2 text-right tabular-nums">{fmtCount(row.now)}</td>
        <td className="px-2 text-right tabular-nums"><Change value={row.change} /></td>
        <td className="pl-2 pr-3 text-right">
          <span className={`text-[11px] font-bold ${row.restored ? 'text-teal-700' : 'text-slate-500'}`}>{row.restored ? 'Restored' : 'Kept as is'}</span>
        </td>
      </tr>
      {open && row.collections.map(c => (
        <tr key={c.collection} className="bg-slate-50/70 text-xs text-slate-600">
          <td className="py-1.5 pl-8 pr-2 font-mono">{c.collection}</td>
          <td className="px-2 text-right tabular-nums">{fmtCount(c.in_backup)}</td>
          <td className="px-2 text-right tabular-nums">{fmtCount(c.now)}</td>
          <td className="px-2 text-right tabular-nums"><Change value={c.change} /></td>
          <td className="pl-2 pr-3 text-right text-[11px]">{c.restored ? 'Restored' : 'Kept'}</td>
        </tr>
      ))}
    </>
  );
};

const Fact = ({ label, value, testId }) => (
  <div className="min-w-0 rounded-lg border border-slate-200 bg-slate-50/60 px-3 py-2">
    <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
    <p className="mt-0.5 break-words text-sm font-bold text-slate-900" data-testid={testId}>{value}</p>
  </div>
);

const CheckResult = ({ check }) => (
  <div data-testid="backup-check-result" className={`rounded-xl border px-4 py-3 text-sm ${check.passed ? 'border-emerald-200 bg-emerald-50 text-emerald-900' : 'border-rose-200 bg-rose-50 text-rose-900'}`}>
    <p className="flex items-center gap-2 font-extrabold"><ShieldCheck className="h-4 w-4" />{check.passed ? 'Recovery check passed' : 'Recovery check failed'}</p>
    <p className="mt-1 text-xs">Server copy: {check.server_copy} · Off-server copy: {check.off_server_copy} · opened from {check.opened_from} · {fmtCount(check.records)} records counted {check.counts_match ? '(all counts match ✓)' : '(counts differ ✗)'} · {fmtWhen(check.checked_at)}</p>
  </div>
);

export const BackupDetailSheet = ({ backupId, canManage, onClose, onRestore, onChanged }) => {
  const [detail, setDetail] = useState(null);
  const [busy, setBusy] = useState('');
  const [check, setCheck] = useState(null);
  useEffect(() => {
    if (!backupId) return;
    setDetail(null); setCheck(null);
    api.get(`/api/admin/backups/${backupId}`).then(r => { setDetail(r.data); setCheck(r.data.backup.last_check || null); })
      .catch(async e => { toast.error(await errorMessage(e, 'Backup could not be opened')); onClose(); });
  }, [backupId, onClose]);
  const runCheck = async () => {
    setBusy('check');
    try {
      const r = await api.post(`/api/admin/backups/${backupId}/verify`, {}, { timeout: 300000 });
      setCheck(r.data.check);
      toast[r.data.check.passed ? 'success' : 'error'](r.data.check.passed ? 'Backup opened and every record counted ✓' : 'Backup check failed');
      onChanged();
    } catch (e) { toast.error(await errorMessage(e, 'Check could not be completed')); } finally { setBusy(''); }
  };
  const download = async () => {
    setBusy('excel');
    try { await downloadFile(`/api/admin/backups/${backupId}/excel`, {}, 'SitePe_backup.xlsx'); toast.success('Excel of this backup downloaded'); }
    catch (e) { toast.error(await errorMessage(e, 'Excel could not be made')); } finally { setBusy(''); }
  };
  const b = detail?.backup;
  return (
    <Sheet open={!!backupId} onOpenChange={open => !open && onClose()}>
      <SheetContent side="right" className="w-full overflow-y-auto p-0 sm:max-w-2xl [&>button]:text-white" data-testid="backup-detail-panel">
        <div className="bg-gradient-to-br from-teal-700 to-cyan-700 px-6 pb-5 pt-6 text-white">
          <SheetHeader className="text-left">
            <SheetTitle className="text-white">Backup inspection</SheetTitle>
            <SheetDescription className="text-teal-50">{b ? `${fmtWhen(b.created_at)} · by ${b.created_by}` : 'Opening…'}</SheetDescription>
          </SheetHeader>
          {b && <span className={`mt-3 inline-block rounded-md border px-2 py-0.5 text-xs font-bold ${KIND_STYLE[b.kind] || KIND_STYLE.manual}`}>{b.kind_label}</span>}
          {b?.note && <p className="mt-2 text-xs text-teal-50">{b.note}</p>}
        </div>
        {!detail && <div className="flex items-center gap-2 p-6 text-sm text-slate-500"><Loader2 className="h-4 w-4 animate-spin" />Opening backup…</div>}
        {detail && <div className="space-y-5 p-6">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            <Fact label="Records" value={fmtCount(b.total_records)} testId="backup-detail-records" />
            <Fact label="Size" value={fmtBytes(b.size_bytes)} testId="backup-detail-size" />
            <Fact label="Server copy" value={b.local_ok ? 'Saved ✓' : 'Missing'} testId="backup-detail-server" />
            <Fact label="Off-server copy" value={b.remote_verified ? 'Saved & verified ✓' : b.remote_ok ? 'Saved' : 'Missing'} testId="backup-detail-offserver" />
            <Fact label="Fingerprint" value={<span className="font-mono">{b.sha256?.slice(0, 12)}</span>} />
            <Fact label="Errors" value={b.errors?.length ? b.errors.join('; ') : 'None'} />
          </div>
          {check && <CheckResult check={check} />}
          {canManage && <div className="flex flex-wrap gap-2">
            <Button variant="outline" onClick={runCheck} disabled={!!busy} data-testid="backup-verify-dryrun-btn">
              {busy === 'check' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <ShieldCheck className="mr-2 h-4 w-4" />}Check backup
            </Button>
            <Button variant="outline" onClick={download} disabled={!!busy} data-testid="backup-download-single-excel-btn">
              {busy === 'excel' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Download className="mr-2 h-4 w-4" />}Download as Excel
            </Button>
            <Button onClick={() => onRestore(b)} disabled={!!busy} data-testid="backup-restore-action-btn" className="bg-rose-600 text-white hover:bg-rose-700">
              <RotateCcw className="mr-2 h-4 w-4" />Restore this backup
            </Button>
          </div>}
          {!canManage && <p className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600" data-testid="backup-owner-only-note">Only the company owner can check, download or restore backups.</p>}
          <div>
            <h3 className="text-sm font-extrabold text-slate-900">In backup vs now</h3>
            <p className="text-xs text-slate-500">Tap a module to see each list. “Restored” lists are put back exactly as in this backup.</p>
            <div className="mt-2 overflow-x-auto rounded-xl border border-slate-200">
              <table className="w-full min-w-[30rem] text-sm" data-testid="backup-compare-table">
                <thead className="bg-teal-50/70 text-[10px] font-extrabold uppercase tracking-wider text-teal-800">
                  <tr><th className="py-2 pl-3 text-left">Module</th><th className="px-2 text-right">In backup</th><th className="px-2 text-right">Now</th><th className="px-2 text-right">Change</th><th className="pl-2 pr-3 text-right">On restore</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">{detail.comparison.map(row => <ModuleRow key={row.module} row={row} />)}</tbody>
              </table>
            </div>
          </div>
          <div data-testid="backup-kept-on-restore">
            <p className="text-xs font-bold text-slate-700">Never changed by a restore</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5">{detail.kept_on_restore.map(k => <span key={k} className="rounded-md border border-slate-200 bg-white px-2 py-0.5 text-xs text-slate-600">{k}</span>)}</div>
          </div>
        </div>}
      </SheetContent>
    </Sheet>
  );
};
