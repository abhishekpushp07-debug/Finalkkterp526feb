import React, { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CloudOff, LockKeyhole, RefreshCw, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../services/managedAxios';
import { Button } from '../components/ui/button';

export default function BackupPage() {
  const { user } = useAuth();
  const allowed = Boolean(user?.is_owner || user?.is_admin || user?.is_ceo);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const load = useCallback(async () => {
    if (!allowed) { setLoading(false); return; }
    setLoading(true);
    setError('');
    try {
      const response = await api.get('/api/admin/backups');
      setHealth(response.data);
    } catch {
      setError('Backup status could not be verified.');
    } finally { setLoading(false); }
  }, [allowed]);
  useEffect(() => { load(); }, [load]);

  if (!allowed) return <div role="alert" data-testid="backup-access-denied" className="p-6 text-slate-700">Company administrator access required.</div>;

  return <div className="mx-auto w-full max-w-4xl space-y-8" data-testid="backup-page">
    <header className="flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 className="text-3xl font-bold text-slate-900" data-testid="backup-title">Data protection</h1>
        <p className="mt-2 text-sm text-slate-500" data-testid="backup-subtitle">Backup & recovery status</p>
      </div>
      <Button variant="outline" onClick={load} disabled={loading} data-testid="backup-refresh-button">
        <RefreshCw className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`} />{loading ? 'Checking…' : 'Refresh status'}
      </Button>
    </header>

    {error && <div role="alert" data-testid="backup-error" className="border-l-4 border-red-500 bg-red-50 p-4 text-sm text-red-800">{error}</div>}
    {loading && !health && <p role="status" data-testid="backup-loading">Checking protection status…</p>}
    {health && <>
      <section className="border-y border-amber-200 bg-amber-50 px-4 py-5" role="status" data-testid="backup-protection-status">
        <div className="flex items-start gap-3">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div className="min-w-0">
            <h2 className="text-lg font-semibold text-amber-950" data-testid="backup-status-label">Setup required</h2>
            <p className="mt-1 text-sm text-amber-900" data-testid="backup-status-message">{health.message}</p>
          </div>
        </div>
      </section>
      <dl className="grid grid-cols-1 gap-6 border-b border-slate-200 pb-8 sm:grid-cols-3">
        {[
          ['daily', RefreshCw, 'Daily automatic backup', 'Not active'],
          ['off-server', CloudOff, 'Off-server recovery copy', 'Not verified'],
          ['restore', ShieldCheck, 'Recovery test', 'Pending'],
        ].map(([id, Icon, label, value]) => <div key={id} className="min-w-0">
          <Icon className="mb-3 h-5 w-5 text-slate-500" />
          <dt className="text-sm text-slate-500" data-testid={`backup-${id}-label`}>{label}</dt>
          <dd className="mt-1 text-base font-semibold text-slate-800" data-testid={`backup-${id}-value`}>{value}</dd>
        </div>)}
      </dl>
      <section className="flex items-start gap-3" data-testid="backup-recovery-safety">
        <LockKeyhole className="mt-0.5 h-5 w-5 shrink-0 text-teal-700" />
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Existing data preserved</h2>
          <p className="mt-1 text-sm text-slate-600" data-testid="backup-recovery-message">Global restore, reset and archive deletion are disabled. Existing archive files have not been deleted.</p>
          <p className="mt-3 text-sm text-slate-500" data-testid="backup-recovery-window">A daily backup can leave up to 24 hours of changes outside the latest recovery point. Zero data loss is not guaranteed.</p>
        </div>
      </section>
    </>}
  </div>;
}