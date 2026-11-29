import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ClipboardList, X } from 'lucide-react';
import axios from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { useAlertAnswered } from '../alerts/AlertSlot';

const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 });
const names = list => list.slice(0, 3).map(m => m.party_name).join(', ') + (list.length > 3 ? ` aur ${list.length - 3}` : '');

// Evening haazri alert for the site in-charge: appears once the 8 PM summary is made; figures are live.
export const HaazriAlert = () => {
  const { user, hasPermission } = useAuth();
  const navigate = useNavigate();
  const allowed = Boolean(user) && !user.is_ceo && hasPermission('operations.labour_register.view');
  const [alert, setAlert] = useState(null);
  const key = alert ? `sitepe.haazri-alert.${user?.id}.${alert.day}` : '';
  const [hiddenKey, setHiddenKey] = useState('');
  const [asked, setAsked] = useState(false);
  useAlertAnswered('haazri', asked || !allowed);

  useEffect(() => {
    if (!allowed) return undefined;
    let live = true;
    const load = () => axios.get('/api/labour-register/haazri-alert', { _cancelGroup: 'haazri-alert' })
      .then(res => { if (live) { setAlert(res.data.alert || null); setAsked(true); } }).catch(() => { if (live) setAsked(true); });
    load();
    window.addEventListener('focus', load);
    window.addEventListener('sitepe:haazri-alert-refresh', load);
    return () => { live = false; window.removeEventListener('focus', load); window.removeEventListener('sitepe:haazri-alert-refresh', load); };
  }, [allowed, user?.id]);

  if (!alert || hiddenKey === key || sessionStorage.getItem(key) === '1') return null;
  const dismiss = () => { sessionStorage.setItem(key, '1'); setHiddenKey(key); };
  const missing = alert.sites.reduce((n, s) => n + s.missing.length, 0);
  const text = alert.sites.map(s => `${s.site_name}: ${qty(s.headcount)} log, ${s.contractors.length} contractor${s.missing.length ? ` · baaki ${names(s.missing)}` : ''}`).join(' | ');
  return (
    <div role="alert" data-testid="haazri-alert" className={`mb-4 flex flex-wrap items-center gap-3 rounded-2xl px-5 py-3 shadow-lg ${missing ? 'bg-amber-500 text-slate-950 shadow-amber-500/20' : 'bg-emerald-600 text-white shadow-emerald-600/20'}`}>
      <ClipboardList className="h-5 w-5 shrink-0" />
      <p className="min-w-0 flex-1 text-sm font-semibold" data-testid="haazri-alert-text">Aaj ki haazri · {text}{missing ? '. Baaki entry aaj hi bhariye.' : ''}</p>
      <button type="button" onClick={() => navigate('/labour-register')} data-testid="haazri-alert-open" className="rounded-full bg-white px-4 py-1.5 text-sm font-bold text-slate-900 transition-colors hover:bg-slate-100">Bhariye</button>
      <button type="button" aria-label="Alert band karo" onClick={dismiss} data-testid="haazri-alert-dismiss" className="rounded-full p-1.5 transition-colors hover:bg-black/10"><X className="h-4 w-4" /></button>
    </div>
  );
};
