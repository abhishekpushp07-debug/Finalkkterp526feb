import React, { useCallback, useEffect, useRef, useState } from 'react';
import { DatabaseBackup, Download, FileArchive, Loader2, LockKeyhole, RefreshCw, Undo2, Upload } from 'lucide-react';
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import api from '../services/managedAxios';
import { downloadFile, errorMessage } from '../services/fileDownload';
import { Button } from '../components/ui/button';
import { BackupHealthStrip } from '../components/backups/BackupHealthStrip';
import { BackupTimeline } from '../components/backups/BackupTimeline';
import { BackupDetailSheet } from '../components/backups/BackupDetailSheet';
import { RestoreDialog } from '../components/backups/RestoreDialog';
import { SAFETY_KINDS, fmtWhen } from '../components/backups/backupFormat';

const UndoBanner = ({ safety, onUndo }) => (
  <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-sky-200 bg-sky-50 px-4 py-3" data-testid="backup-undo-banner">
    <p className="min-w-0 text-sm text-sky-900"><span className="font-bold">Last restore: {fmtWhen(safety.created_at)}.</span> Your data from just before it is saved as a safety copy.</p>
    <Button variant="outline" size="sm" onClick={() => onUndo(safety)} data-testid="backup-undo-last-restore-btn"><Undo2 className="mr-2 h-4 w-4" />Undo last restore</Button>
  </div>
);

const AccessDenied = () => (
  <div className="flex min-h-[60vh] items-center justify-center px-4">
    <div role="alert" data-testid="backup-access-denied" className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-[0_8px_30px_rgba(15,23,42,0.06)]">
      <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-50"><LockKeyhole className="h-6 w-6 text-teal-700" /></span>
      <h1 className="mt-4 text-lg font-extrabold text-slate-900">Owner & admins only</h1>
      <p className="mt-1 text-sm text-slate-500">Backups and restore are kept for the company owner. Ask your owner if you need an old copy of the data.</p>
      <Link to="/dashboard" data-testid="backup-access-denied-home" className="mt-5 inline-flex rounded-lg bg-teal-700 px-4 py-2 text-sm font-bold text-white hover:bg-teal-800">Go to dashboard</Link>
    </div>
  </div>
);

const UploadButton = ({ busy, onFile }) => {
  const ref = useRef(null);
  return (
    <>
      <input ref={ref} type="file" accept=".gz,application/gzip" className="hidden" data-testid="backup-upload-file-input"
        onChange={e => { const f = e.target.files?.[0]; e.target.value = ''; if (f) onFile(f); }} />
      <Button variant="outline" onClick={() => ref.current?.click()} disabled={!!busy} data-testid="backup-upload-file-button">
        {busy === 'upload' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Upload className="mr-2 h-4 w-4" />}Upload backup file
      </Button>
    </>
  );
};

const Header = ({ canManage, busy, loading, latest, onRun, onExcel, onLatest, onUpload, onRefresh }) => (
  <header className="flex flex-wrap items-end justify-between gap-4">
    <div className="min-w-0">
      <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">Owner · Super Admin</p>
      <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl" data-testid="backup-title">Backups &amp; Data Protection</h1>
      <p className="mt-1 text-sm text-slate-500" data-testid="backup-subtitle">Automatic copy every night at 2:00 AM IST · kept 30 days · one-tap restore with undo · Excel + full data file download</p>
    </div>
    <div className="flex flex-wrap gap-2">
      <Button variant="outline" onClick={onRefresh} disabled={loading} data-testid="backup-refresh-button"><RefreshCw className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`} />Refresh</Button>
      {canManage && <>
        <Button variant="outline" onClick={onExcel} disabled={!!busy} data-testid="backup-download-excel-button">
          {busy === 'excel' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Download className="mr-2 h-4 w-4" />}Download all data (Excel)
        </Button>
        <Button variant="outline" onClick={onLatest} disabled={!!busy || !latest} data-testid="backup-download-latest-file-button">
          {busy === 'file' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <FileArchive className="mr-2 h-4 w-4" />}Download latest backup file
        </Button>
        <UploadButton busy={busy} onFile={onUpload} />
        <Button onClick={onRun} disabled={!!busy} data-testid="backup-run-now-button" className="bg-gradient-to-r from-teal-600 to-cyan-600 text-white shadow-[0_6px_18px_rgba(13,148,136,0.3)] hover:from-teal-700 hover:to-cyan-700">
          {busy === 'run' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <DatabaseBackup className="mr-2 h-4 w-4" />}{busy === 'run' ? 'Backing up…' : 'Back up now'}
        </Button>
      </>}
    </div>
  </header>
);

export default function BackupPage() {
  const { user } = useAuth();
  const allowed = Boolean(user?.is_owner || user?.is_admin);
  const [health, setHealth] = useState(null);
  const [segments, setSegments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState('');
  const [selected, setSelected] = useState(null);
  const [restoreTarget, setRestoreTarget] = useState(null);
  const load = useCallback(async () => {
    if (!allowed) { setLoading(false); return; }
    setLoading(true); setError('');
    try {
      const [h, l] = await Promise.all([api.get('/api/admin/backups'), api.get('/api/admin/backups/list')]);
      setHealth(h.data); setSegments(l.data.segments || []);
    } catch (e) { setError(await errorMessage(e, 'Backup status could not be loaded.')); } finally { setLoading(false); }
  }, [allowed]);
  useEffect(() => { load(); }, [load]);
  const closeDetail = useCallback(() => setSelected(null), []);

  const runNow = async () => {
    setBusy('run');
    try {
      const r = await api.post('/api/admin/backups/run', {}, { timeout: 600000 });
      toast.success(`Backup saved · ${r.data.backup.total_records.toLocaleString('en-IN')} records`);
      await load(); setSelected(r.data.backup.id);
    } catch (e) { toast.error(await errorMessage(e, 'Backup could not be saved')); } finally { setBusy(''); }
  };
  const liveExcel = async () => {
    setBusy('excel');
    try { await downloadFile('/api/admin/backups/live/excel', {}, 'SitePe_all_entries.xlsx'); toast.success('Excel of all entries downloaded'); }
    catch (e) { toast.error(await errorMessage(e, 'Excel could not be made')); } finally { setBusy(''); }
  };
  const latestReady = segments.flatMap(s => s.backups).find(b => b.status === 'ready');
  const latestFile = async () => {
    setBusy('file');
    try { await downloadFile(`/api/admin/backups/${latestReady.id}/file`, {}, 'SitePe_full_backup.json.gz'); toast.success('Latest full backup file downloaded'); }
    catch (e) { toast.error(await errorMessage(e, 'Data file could not be made')); } finally { setBusy(''); }
  };
  const upload = async file => {
    setBusy('upload');
    try {
      const r = await api.post('/api/admin/backups/import', file, { headers: { 'Content-Type': 'application/gzip' }, timeout: 600000 });
      toast.success(`Backup file checked and added · ${r.data.backup.total_records.toLocaleString('en-IN')} records — open it to restore`);
      await load(); setSelected(r.data.backup.id);
    } catch (e) { toast.error(await errorMessage(e, 'Backup file could not be used')); } finally { setBusy(''); }
  };

  if (!allowed) return <AccessDenied />;
  const all = segments.flatMap(s => s.backups);
  const newest = all[0];
  const undoable = newest && SAFETY_KINDS.includes(newest.kind) && newest.undo_for ? newest : null;
  const canManage = Boolean(health?.can_manage);

  return (
    <div className="min-h-screen min-w-0 bg-gradient-to-br from-slate-50 via-slate-100 to-slate-200/70" data-testid="backup-page">
      <div className="mx-auto w-full max-w-6xl space-y-6 px-4 py-6 sm:px-6">
        <Header canManage={canManage} busy={busy} loading={loading} latest={latestReady} onRun={runNow} onExcel={liveExcel}
          onLatest={latestFile} onUpload={upload} onRefresh={load} />
        {error && <div role="alert" data-testid="backup-error" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">{error}</div>}
        {loading && !health && <p role="status" className="flex items-center gap-2 text-sm text-slate-500" data-testid="backup-loading"><Loader2 className="h-4 w-4 animate-spin" />Checking protection status…</p>}
        {health && <>
          {!canManage && <p className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600" data-testid="backup-readonly-note"><LockKeyhole className="h-4 w-4 text-teal-700" />You can see backup status. Only the company owner can back up, download or restore.</p>}
          {canManage && undoable && <UndoBanner safety={undoable} onUndo={b => setRestoreTarget({ backup: b, undo: true })} />}
          <BackupHealthStrip health={health} />
          <BackupTimeline segments={segments} selectedId={selected} onSelect={setSelected} />
        </>}
      </div>
      <BackupDetailSheet backupId={selected} canManage={canManage} onClose={closeDetail} onChanged={load}
        onRestore={b => setRestoreTarget({ backup: b, undo: false })} />
      <RestoreDialog target={restoreTarget} onClose={() => setRestoreTarget(null)}
        onRestored={() => { setSelected(null); load(); }}
        onUndo={b => setRestoreTarget({ backup: b, undo: true })} />
    </div>
  );
}
