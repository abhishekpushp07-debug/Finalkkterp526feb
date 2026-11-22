import React, { useCallback, useEffect, useState } from 'react';
import { BellRing, CheckCheck, Loader2, ShieldCheck } from 'lucide-react';
import { toast } from 'sonner';
import api from '../services/managedAxios';
import { apiError } from '../services/driveApi';
import { AlertCard } from '../components/alerts/AlertCard';
import { AlertEmailCard } from '../components/alerts/AlertEmailCard';
import { ALERTS_CHANGED } from '../components/alerts/OwnerAlertBanner';
import { Tile } from '../components/tracking/TrackingParts';

const FILTERS = [{ key: 'open', label: 'Naye (dekhne baaki)' }, { key: 'all', label: 'Sab' }];

export default function OwnerAlertsPage() {
  const [status, setStatus] = useState('open');
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get('/api/owner-alerts', { params: { status, limit: 200 } })
    .then((res) => { setData(res.data); setError(''); }).catch(e => setError(apiError(e, 'Alerts load nahi hue'))), [status]);
  useEffect(() => { setData(null); load(); }, [load]);

  const mark = async (path) => {
    setBusy(true);
    try { const res = await api.post(path, {}); toast.success(res.data.message); await load(); window.dispatchEvent(new Event(ALERTS_CHANGED)); }
    catch (e) { toast.error(apiError(e, 'Kaam nahi hua')); } finally { setBusy(false); }
  };

  return (
    <div className="mx-auto max-w-[1200px] space-y-6 pb-10" data-testid="owner-alerts-page">
      <header className="rounded-3xl bg-slate-950 px-6 py-6 text-white shadow-xl md:px-8">
        <div className="flex items-start gap-4">
          <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-red-500 text-white"><BellRing className="h-6 w-6" /></span>
          <div>
            <h1 className="text-3xl font-black tracking-tight md:text-4xl" data-testid="owner-alerts-title">Owner Alerts</h1>
            <p className="mt-1 max-w-2xl text-sm text-slate-300">Jo entry check ho chuki thi, use baad me kisi ne badla ya hataya to yahan laal alert aata hai: kisne, kab aur kya badla. Owner ke apne badlaav par alert nahi banta.</p>
          </div>
        </div>
      </header>
      {error && <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="owner-alerts-error">{error}</p>}
      {data && (
        <div className="grid grid-cols-2 gap-3">
          <Tile label="Naye red alert" value={data.open} tone={data.open ? 'red' : 'green'} sub={data.open ? 'Dekhne baaki hain' : 'Sab dekh liye'} testId="owner-alerts-open" />
          <Tile label="Ab tak kul" value={data.total} testId="owner-alerts-total" />
        </div>
      )}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex rounded-full bg-slate-200/70 p-1" role="tablist">
          {FILTERS.map(f => (
            <button key={f.key} type="button" role="tab" aria-selected={status === f.key} onClick={() => setStatus(f.key)} data-testid={`owner-alerts-filter-${f.key}`}
              className={`rounded-full px-4 py-2 text-sm font-bold transition-colors ${status === f.key ? 'bg-slate-950 text-white' : 'text-slate-700 hover:bg-white'}`}>{f.label}</button>
          ))}
        </div>
        {data?.open > 0 && (
          <button type="button" disabled={busy} onClick={() => mark('/api/owner-alerts/seen-all')} data-testid="owner-alerts-seen-all"
            className="flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-800 transition-colors hover:bg-slate-50 disabled:opacity-50"><CheckCheck className="h-4 w-4" />Sab dekh liye</button>
        )}
      </div>
      {!data && !error && <div className="flex items-center gap-2 py-8 text-sm text-slate-500" data-testid="owner-alerts-loading"><Loader2 className="h-4 w-4 animate-spin" />Alerts aa rahe hain…</div>}
      <div className="space-y-3" data-testid="owner-alerts-list">
        {data?.alerts.map(alert => <AlertCard key={alert.id} alert={alert} busy={busy} onSeen={id => mark(`/api/owner-alerts/${id}/seen`)} />)}
        {data && !data.alerts.length && (
          <div className="flex flex-col items-center gap-2 rounded-2xl border border-dashed border-emerald-300 bg-emerald-50/60 px-4 py-12 text-center" data-testid="owner-alerts-empty">
            <ShieldCheck className="h-8 w-8 text-emerald-600" />
            <p className="text-sm font-semibold text-emerald-900">{status === 'open' ? 'Koi naya red alert nahi. Check hui koi entry badli nahi gayi.' : 'Ab tak koi red alert nahi bana.'}</p>
          </div>
        )}
      </div>
      <AlertEmailCard />
    </div>
  );
}
