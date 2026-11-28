import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Loader2, ShieldAlert, Trash2, XCircle } from 'lucide-react';
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { apiError, fmtWhen } from './siteFormat';

const Ready = ({ ok, children, testId }) => (
  <span className="inline-flex items-center gap-1.5 text-xs text-slate-600" data-testid={testId} data-ok={ok ? 'yes' : 'no'}>
    {ok ? <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> : <XCircle className="h-3.5 w-3.5 text-rose-600" />}{children}</span>
);

// The owner's own switch for this one company. Off = no photo is ever deleted.
export const PhotoSwitchCard = ({ onChanged }) => {
  const [state, setState] = useState(null);
  const [asking, setAsking] = useState(false);
  const [typed, setTyped] = useState('');
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get('/api/site-photos/switch').then(r => setState(r.data)).catch(() => {}), []);
  useEffect(() => { load(); }, [load]);
  if (!state) return null;
  const ready = state.ready.supabase && Boolean(state.ready.delete_test_at);
  const nameMatches = typed.trim().toLowerCase() === (state.company_name || '').trim().toLowerCase();
  const flip = async on => {
    setBusy(true);
    try {
      setState((await api.post('/api/site-photos/switch', { on, confirm_name: typed.trim() })).data);
      toast.success(on ? 'Photo delete is on for this company' : 'Photo delete is off. Every photo still there is kept.');
      setAsking(false); setTyped(''); onChanged();
    } catch (e) { toast.error(apiError(e, 'The switch could not be changed.')); } finally { setBusy(false); }
  };
  return (
    <section className={`rounded-2xl border p-4 ${state.on ? 'border-rose-200 bg-rose-50/50' : 'border-slate-200 bg-white'}`} data-testid="photo-switch-card" data-on={state.on ? 'yes' : 'no'}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 flex-1 basis-64 items-start gap-3">
          <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${state.on ? 'bg-rose-100 text-rose-700' : 'bg-slate-100 text-slate-600'}`}><Trash2 className="h-4 w-4" /></span>
          <div className="min-w-0 space-y-1">
            <p className="flex flex-wrap items-center gap-2 text-sm font-extrabold text-slate-900">Photo delete · {state.company_name}
              <span className={`rounded-full px-2 py-0.5 text-[10px] font-black uppercase tracking-wide ${state.on ? 'bg-rose-600 text-white' : 'bg-slate-200 text-slate-700'}`} data-testid="photo-switch-state">{state.on ? 'On' : 'Off'}</span></p>
            <p className="text-xs text-slate-600" data-testid="photo-switch-text">{state.on
              ? `When a site is made inactive, its photos are deleted for ever after 7 days (Restore any time in the 7 days). Sites that were already inactive start only when you press Delete photos. Turned on ${fmtWhen(state.at)} by ${state.by_name}.`
              : 'Off: no photo is deleted. Photos of inactive sites are kept as they are. Only you can turn this on, and only for this company.'}</p>
            {!state.on && <p className="flex flex-wrap gap-x-4 gap-y-1">
              <Ready ok={state.ready.supabase} testId="photo-switch-ready-supabase">Supabase storage connected</Ready>
              <Ready ok={Boolean(state.ready.delete_test_at)} testId="photo-switch-ready-test">{state.ready.delete_test_at ? `Delete test passed · ${fmtWhen(state.ready.delete_test_at)}` : <>Delete test not run yet (<Link to="/settings/storage" className="font-bold text-teal-700 underline" data-testid="photo-switch-storage-link">Photo Storage</Link>)</>}</Ready>
            </p>}
          </div>
        </div>
        {state.on
          ? <Button variant="outline" size="sm" disabled={busy} onClick={() => flip(false)} data-testid="photo-switch-off-btn">{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Turn off</Button>
          : <Button variant="outline" size="sm" disabled={!ready} onClick={() => setAsking(true)} data-testid="photo-switch-on-btn" className="border-rose-300 text-rose-800 hover:bg-rose-50">Turn on…</Button>}
      </div>
      {asking && <Dialog open onOpenChange={open => { if (!open && !busy) { setAsking(false); setTyped(''); } }}>
        <DialogContent className="max-w-md rounded-3xl" data-testid="photo-switch-dialog">
          <DialogHeader className="text-left">
            <DialogTitle className="flex items-center gap-2 text-lg font-black tracking-tight text-slate-900"><ShieldAlert className="h-5 w-5 text-rose-700" />Turn on photo delete</DialogTitle>
            <DialogDescription className="text-sm text-slate-600">From now on, when you make a site of {state.company_name} inactive, its photos and documents are deleted for ever 7 days later. Entries, ledgers and totals are never touched. A deleted photo cannot come back, not even from a backup.</DialogDescription>
          </DialogHeader>
          <label className="block text-sm font-semibold text-slate-800">Type the company name to confirm
            <Input value={typed} onChange={e => setTyped(e.target.value)} placeholder={state.company_name} autoComplete="off" data-testid="photo-switch-confirm-name" className="mt-1" />
            <span className="mt-1 block text-xs font-normal text-slate-500">Company name: <span className="font-bold text-slate-800" data-testid="photo-switch-expected-name">{state.company_name}</span></span></label>
          <div className="flex justify-end gap-2">
            <Button variant="outline" disabled={busy} onClick={() => { setAsking(false); setTyped(''); }} data-testid="photo-switch-cancel">Cancel</Button>
            <Button disabled={!nameMatches || busy} onClick={() => flip(true)} data-testid="photo-switch-confirm" className="bg-rose-700 text-white hover:bg-rose-800">{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Turn on</Button>
          </div>
        </DialogContent>
      </Dialog>}
    </section>
  );
};
