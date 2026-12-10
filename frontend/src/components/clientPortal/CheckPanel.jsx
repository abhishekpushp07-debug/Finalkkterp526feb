// Settings > Client Portal > one client: the Check (4 looks per ticked report), reports the guard stopped, and the access log.
import React, { useState } from 'react';
import { AlertTriangle, CheckCircle2, History, Loader2, Play, RotateCcw } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import api from '../../services/managedAxios';
import { words } from './clientApi';
import { KIND_WORDS, when } from './portalWords';

// Real Insights Check: how many figures were compared to the website's own (paise exact), and which ones differ.
const numbersWords = n => {
  if (!n) return 'Numbers: check nahi hua';
  if (n.tested === false || (n.tested === undefined && !(n.lines || []).length)) return 'Numbers: alag milaan nahi';
  const bad = (n.lines || []).filter(l => !l.ok).length;
  return bad ? `Numbers alag (${bad} / ${n.lines.length} milaan)` : `Numbers barabar (${n.lines.length} milaan)`;
};

const NumberMisses = ({ r }) => (r.numbers?.lines || []).filter(l => !l.ok).slice(0, 6).map((l, i) => (
  <p key={i} className="text-rose-700" data-testid={`portal-check-miss-${r.id}-${i}`}>{l.name}: {String(l.left)} ≠ {String(l.right)}</p>
));

const CheckRow = ({ r }) => (
  <li className={`rounded-lg border px-3 py-2 text-xs ${r.ok ? 'border-emerald-200 bg-emerald-50/50' : 'border-rose-200 bg-rose-50'}`} data-testid={`portal-check-row-${r.id}`}>
    <p className="flex items-center gap-1.5 font-bold text-slate-800">{r.ok ? <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> : <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />}{r.name}</p>
    <p className="mt-0.5 text-slate-600"><span data-testid={`portal-check-numbers-${r.id}`}>{numbersWords(r.numbers)}</span> · Bahar ki site {r.sites_ok ? 'nahi' : 'dikhi'} · Andar ke naam {r.people_ok ? 'chhupe' : 'dikhe'}{r.error ? ` · ${r.error}` : ''}</p>
    {[].concat(r.why || []).map((w, i) => <p key={i} className="text-rose-700">{w}</p>)}
    <NumberMisses r={r} />
    {(r.differences || []).length > 0 && <p className="mt-1 text-slate-500" data-testid={`portal-check-diff-${r.id}`}>Owner ke site-filter se farak: {r.differences.map(d => `${d.label}: hamara ${d.ours} · client ${d.client}`).join(' · ')}</p>}
  </li>
);

export const CheckPanel = ({ client, names = {}, onChanged }) => {
  const [busy, setBusy] = useState('');
  const [log, setLog] = useState(null);
  const check = client.portal.check;
  const paused = Object.entries(client.portal.paused || {});
  const runCheck = async () => {
    setBusy('check');
    try { const res = await api.post(`/api/client-portal/admin/clients/${client.id}/check`); toast[res.data.check.ok ? 'success' : 'error'](res.data.message); onChanged(); }
    catch (e) { toast.error(words(e, 'Check nahi chala')); } finally { setBusy(''); }
  };
  const resume = async rid => {
    setBusy(rid);
    try { toast.success((await api.post(`/api/client-portal/admin/clients/${client.id}/resume/${rid}`)).data.message); onChanged(); }
    catch (e) { toast.error(words(e, 'Report On nahi hui')); } finally { setBusy(''); }
  };
  const openLog = async () => {
    setBusy('log');
    try { setLog((await api.get(`/api/client-portal/admin/clients/${client.id}/log`)).data.log || []); }
    catch (e) { toast.error(words(e, 'Log nahi khula')); } finally { setBusy(''); }
  };
  return (
    <div className="space-y-3" data-testid={`portal-check-${client.id}`}>
      {paused.map(([rid, p]) => (
        <div key={rid} role="alert" className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-300 bg-rose-50 px-3 py-2" data-testid={`portal-paused-${rid}`}>
          <p className="text-xs text-rose-800"><b>Report ruki:</b> {names[rid] || rid} · {p.why} · {when(p.at)}</p>
          <Button size="sm" variant="outline" onClick={() => resume(rid)} disabled={!!busy} className="border-rose-300 bg-white text-rose-800" data-testid={`portal-resume-${rid}`}>
            {busy === rid ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <RotateCcw className="mr-1 h-4 w-4" />}Theek kiya, On karo</Button>
        </div>
      ))}
      <div className="flex flex-wrap items-center gap-2">
        <Button size="sm" variant="outline" onClick={runCheck} disabled={!!busy} data-testid={`portal-run-check-${client.id}`}>{busy === 'check' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Play className="mr-2 h-4 w-4" />}Run check</Button>
        <Button size="sm" variant="outline" onClick={openLog} disabled={!!busy} data-testid={`portal-open-log-${client.id}`}>{busy === 'log' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <History className="mr-2 h-4 w-4" />}Access log</Button>
        {busy === 'check' ? <span className="text-xs font-bold text-slate-500" data-testid={`portal-check-running-${client.id}`}>Check chal raha hai…</span>
          : check && <span className={`text-xs font-bold ${check.ok ? 'text-emerald-700' : 'text-rose-700'}`} data-testid={`portal-check-state-${client.id}`}>{check.ok ? 'Check: sab theek' : check.message ? 'Check: koi report chuni nahi' : 'Check: dikkat'} · {when(check.at)}</span>}
      </div>
      {check && busy !== 'check' && <ul className="space-y-2">{(check.reports || []).map(r => <CheckRow key={r.id} r={r} />)}</ul>}
      {check?.message && busy !== 'check' && <p role="alert" className="text-xs font-semibold text-amber-800" data-testid={`portal-check-message-${client.id}`}>{check.message}</p>}
      {check?.reasons && <p className="text-[11px] text-slate-500">{check.reasons}</p>}
      <ReportModal open={!!log} onClose={() => setLog(null)} title={`${client.name} · Access log`} palette={PALETTE[0]} size="lg" testId={`portal-log-${client.id}`}>
        {log && !log.length && <p className="text-sm text-slate-500" data-testid="portal-log-empty">Abhi kuch nahi.</p>}
        <ul className="max-h-[60vh] space-y-1 overflow-y-auto text-xs">{(log || []).map(r => (
          <li key={r.id} className="grid grid-cols-[7.5rem_1fr] gap-2 border-b border-slate-100 py-1.5" data-testid={`portal-log-row-${r.id}`}>
            <span className="text-slate-500">{when(r.at)}</span>
            <span className="min-w-0 break-words text-slate-700"><b className={r.kind === 'alert' ? 'text-rose-700' : ''}>{KIND_WORDS[r.kind] || r.kind}</b>{r.report_name ? ` · ${r.report_name}` : ''}{r.file ? ` · ${r.file}` : ''}{r.staff_name ? ` · ${r.staff_name}` : ''}{r.role ? ` (${r.role})` : ''}{r.preview ? ' · Owner preview' : ''}{r.why ? ` · ${r.why}` : ''}</span>
          </li>
        ))}</ul>
      </ReportModal>
    </div>
  );
};
