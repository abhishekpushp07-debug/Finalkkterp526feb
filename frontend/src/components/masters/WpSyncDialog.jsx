// Site Works <-> Work Programme (Subcontract S2): see what a copy would do, tick rows, copy. Linked rows never copy twice.
import React, { useEffect, useState } from 'react';
import { ArrowLeftRight, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import axios from '../../services/managedAxios';

const API = '/api/masters/site-works';
const WORD = { create: 'New', link: 'Link (same name)', linked: 'Already linked', skip: 'Skipped' };
const TONE = { create: 'text-emerald-700', link: 'text-sky-700', linked: 'text-slate-500', skip: 'text-amber-700' };

const Side = ({ title, rows, picked, onPick, onPickAll, onCopy, busy, testId }) => {
  const open = rows.filter(r => r.action === 'create' || r.action === 'link');
  const all = open.length > 0 && open.every(r => picked.has(r.id));
  return (
    <section className="space-y-2 rounded-xl border border-slate-200 p-3" data-testid={testId}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-bold text-slate-800">{title}</p>
        {open.length > 0 && <button type="button" className="ml-auto text-xs font-semibold text-teal-700 underline-offset-2 hover:underline" onClick={() => onPickAll(open, !all)} data-testid={`${testId}-pick-all`}>{all ? 'Clear' : `Select all ${open.length}`}</button>}
        <Button size="sm" disabled={busy || !open.some(r => picked.has(r.id))} onClick={onCopy} className="btn-glossy-primary" data-testid={`${testId}-copy`}>
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : `Copy ${open.filter(r => picked.has(r.id)).length}`}</Button>
      </div>
      {!rows.length ? <p className="text-xs text-slate-500">Kuch nahi hai.</p> : (
        <ul className="divide-y divide-slate-100 text-sm">{rows.map(r => {
          const can = r.action === 'create' || r.action === 'link';
          return (
            <li key={r.id} className="flex items-start gap-2 py-1.5" data-testid={`${testId}-row-${r.id}`}>
              <input type="checkbox" className="mt-1" disabled={!can} checked={can && picked.has(r.id)} onChange={() => onPick(r.id)} aria-label={r.name} data-testid={`${testId}-pick-${r.id}`} />
              <div className="min-w-0 flex-1 [overflow-wrap:anywhere]">
                <span className="font-medium text-slate-800">{r.name}</span>{r.active === false && <span className="ml-1 text-[11px] text-slate-500">(inactive)</span>}
                <span className={`ml-2 text-xs font-semibold ${TONE[r.action]}`}>{WORD[r.action]}{r.with_name ? `: ${r.with_name}` : ''}{r.why ? ` · ${r.why}` : ''}</span>
              </div>
            </li>
          );
        })}</ul>
      )}
    </section>
  );
};

export const WpSyncDialog = ({ siteId, canImport, canExport, onClose, onDone }) => {
  const [plan, setPlan] = useState(null);
  const [picked, setPicked] = useState(new Set());
  const [busy, setBusy] = useState('');
  const load = () => axios.get(`${API}/wp-sync`, { params: { site_id: siteId } }).then(r => {
    setPlan(r.data);
    setPicked(new Set());
  }).catch(e => { toast.error(e.response?.data?.detail || 'Work Programme could not be read'); onClose(); });
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const pick = id => setPicked(p => { const next = new Set(p); if (next.has(id)) next.delete(id); else next.add(id); return next; });
  const pickAll = (rows, on) => setPicked(p => { const next = new Set(p); rows.forEach(r => (on ? next.add(r.id) : next.delete(r.id))); return next; });
  const copy = async (side, path, rows) => {
    setBusy(side);
    try {
      const res = await axios.post(`${API}/${path}`, { site_id: siteId, ids: rows.filter(r => picked.has(r.id) && (r.action === 'create' || r.action === 'link')).map(r => r.id) });
      toast.success(res.data.message); onDone(); await load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Copy failed'); } finally { setBusy(''); }
  };
  return (
    <ReportModal open onClose={onClose} title="Work Programme sync" palette={PALETTE[0]} size="md" testId="wp-sync-dialog">
      {!plan ? <div className="flex h-32 items-center justify-center"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
        <div className="space-y-3">
          <p className="flex items-start gap-2 text-xs text-slate-600"><ArrowLeftRight className="mt-0.5 h-4 w-4 shrink-0 text-teal-600" />Tick the rows you want, then Copy. Same name = one work. Linked rows never copy twice. Nothing is renamed or deleted on either side. If a stage is deleted in Work Programme, its work stays here and can be copied to Work Programme again.</p>
          {canImport && <Side title="Work Programme stages → Site Works" rows={plan.from_wp} picked={picked} onPick={pick} onPickAll={pickAll} busy={busy === 'in'} onCopy={() => copy('in', 'import-from-wp', plan.from_wp)} testId="wp-sync-in" />}
          {canExport && <Side title="Site Works → Work Programme stages" rows={plan.to_wp} picked={picked} onPick={pick} onPickAll={pickAll} busy={busy === 'out'} onCopy={() => copy('out', 'export-to-wp', plan.to_wp)} testId="wp-sync-out" />}
          <div className="flex justify-end"><Button variant="outline" onClick={onClose} data-testid="wp-sync-close">Close</Button></div>
        </div>
      )}
    </ReportModal>
  );
};
