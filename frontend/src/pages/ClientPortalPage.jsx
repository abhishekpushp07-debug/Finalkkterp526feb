// Settings > Client Portal (Owner / Super Admin): a client company reads its own sites from its own booking website, read only.
import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, Loader2, RefreshCw } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import api from '../services/managedAxios';
import { Button } from '../components/ui/button';
import { Switch } from '../components/ui/switch';
import { ConfirmYesNo } from '../components/ConfirmYesNo';
import { OwnerOnlyCard } from './AndroidAppPage';
import { words } from '../components/clientPortal/clientApi';
import { ClientPortalCard } from '../components/clientPortal/ClientPortalCard';

export default function ClientPortalPage() {
  const { user } = useAuth();
  const boss = Boolean(user?.is_owner || user?.is_super_admin);
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [askOff, setAskOff] = useState(false);
  const load = useCallback(async () => {
    if (!boss) return;
    setBusy(b => b || 'load'); setError('');
    try { setData((await api.get('/api/client-portal/admin/overview')).data); }
    catch (e) { setError(words(e, 'Client Portal could not be loaded.')); } finally { setBusy(b => (b === 'load' ? '' : b)); }
  }, [boss]);
  useEffect(() => { load(); }, [load]);
  const flip = async on => {
    setBusy('switch'); setAskOff(false);
    try { toast.success((await api.put('/api/client-portal/admin/switch', { enabled: on })).data.message); await load(); }
    catch (e) { toast.error(words(e, 'Switch nahi badla')); } finally { setBusy(''); }
  };
  const guide = async () => {
    setBusy('guide');
    try {
      const res = await api.get('/api/client-portal/admin/guide.zip', { responseType: 'blob' });
      const url = URL.createObjectURL(new Blob([res.data], { type: 'application/zip' }));
      const a = document.createElement('a'); a.href = url; a.download = 'sitepe-client-portal-guide.zip'; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000); toast.success('Guide downloaded');
    } catch (e) { toast.error(words(e, 'Guide download nahi hua')); } finally { setBusy(''); }
  };
  if (!boss) return <OwnerOnlyCard words="Only the Owner or a Super Admin can manage the Client Portal." testId="client-portal-owner-only" />;
  const clients = data?.clients || [];
  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6 sm:px-6" data-testid="client-portal-page">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">Owner / Super Admin</p>
          <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl" data-testid="client-portal-title">Client Portal</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-500">Client company apni booking website se sirf apni sites ki reports dekhti hai: read only, live data. Client ko SitePe login nahi milta.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={guide} disabled={!!busy} data-testid="client-portal-guide">{busy === 'guide' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Download className="mr-2 h-4 w-4" />}Website guide (.zip)</Button>
          <Button variant="outline" onClick={load} disabled={!!busy} data-testid="client-portal-refresh"><RefreshCw className={`mr-2 h-4 w-4 ${busy === 'load' ? 'animate-spin' : ''}`} />Refresh</Button>
        </div>
      </header>
      {error && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800" data-testid="client-portal-error">{error}</p>}
      {!data && busy === 'load' && <div className="h-24 animate-pulse rounded-2xl bg-slate-100" data-testid="client-portal-loading" />}
      {data && (
        <section className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-5" data-testid="client-portal-company-switch">
          <div><p className="text-sm font-extrabold text-slate-900">Company switch</p><p className="text-xs text-slate-500">Off = har client ka portal turant band.</p></div>
          <label className="flex items-center gap-2 text-sm font-bold"><Switch checked={data.enabled} disabled={busy === 'switch'} onCheckedChange={on => (on ? flip(true) : setAskOff(true))} data-testid="client-portal-switch" />{data.enabled ? 'On' : 'Off'}</label>
        </section>
      )}
      {data && !clients.length && <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-500" data-testid="client-portal-empty">Abhi koi client company nahi. <Link to="/settings/masters?tab=client-companies" className="font-bold text-teal-700 underline" data-testid="client-portal-add-client">Data Masters → Client Companies</Link></p>}
      {clients.map(c => <ClientPortalCard key={c.id} client={c} groups={data.reports} companyOn={data.enabled} onChanged={load} />)}
      <ConfirmYesNo open={askOff} title="Client Portal band kare?" message="Har client ka portal turant band ho jayega, khule page bhi. Settings aur keys waise hi rahengi."
        yesLabel="Yes, Off" noLabel="No" busy={busy === 'switch'} onYes={() => flip(false)} onNo={() => setAskOff(false)} testId="client-portal-off-confirm" />
    </div>
  );
}
