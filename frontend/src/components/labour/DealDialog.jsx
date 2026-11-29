import React, { useEffect, useMemo, useState } from 'react';
import { Loader2, Plus, Save, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import { ReportModal } from '../ReportModal';
import { Button } from '../ui/button';
import { errText, fieldClass, lrApi } from './lrKit';
import { blankPart, fromPart, partBody, PartFields, partReady } from './PartFields';

// Owner / Super Admin only. mode: 'new' (a deal with its parts), 'add' (one more part), 'edit' (change a part, with a reason).
export const DealDialog = ({ mode, deal, part, sites, contractors, onClose, onSaved }) => {
  const [head, setHead] = useState({ site_id: '', party_id: '' });
  const [parts, setParts] = useState([blankPart()]);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!mode) return;
    setReason(''); setHead({ site_id: '', party_id: '' });
    setParts([mode === 'edit' && part ? fromPart(part) : blankPart()]);
  }, [mode, part]);
  const partyId = mode === 'new' ? head.party_id : deal?.party_id;
  const services = useMemo(() => contractors.find(c => c.id === partyId)?.services || [], [contractors, partyId]);
  const setPart = (i, value) => setParts(list => list.map((p, j) => (j === i ? value : p)));
  const ready = parts.every(partReady) && (mode !== 'new' || (head.site_id && head.party_id)) && (mode !== 'edit' || reason.trim().length >= 3);
  const save = async () => {
    setBusy(true);
    try {
      const res = mode === 'new' ? await lrApi.createDeal({ ...head, parts: parts.map(p => partBody(p)) })
        : mode === 'add' ? await lrApi.addPart(deal.id, partBody(parts[0], reason))
        : await lrApi.editPart(deal.id, part.id, partBody(parts[0], reason));
      toast.success(res.message);
      onSaved();
    } catch (e) { toast.error(errText(e, 'Deal save nahi hua')); } finally { setBusy(false); }
  };
  const title = mode === 'new' ? 'Naya deal' : mode === 'add' ? 'Hissa jodo' : 'Hissa badlo';
  const subtitle = mode === 'new' ? 'Ek site + ek contractor ka ek deal; usme hisse' : `${deal?.party_name || ''} · ${deal?.site_name || ''}`;
  return (
    <ReportModal open={Boolean(mode)} onClose={onClose} title={title} subtitle={subtitle} size="xl" testId="deal-modal">
      <div className="space-y-4 overflow-y-auto p-5">
        {mode === 'new' && (
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="text-xs font-bold text-slate-600">Site<select className={fieldClass} value={head.site_id} onChange={e => setHead({ ...head, site_id: e.target.value })} data-testid="deal-site">
              <option value="">Site chuniye</option>{sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
            <label className="text-xs font-bold text-slate-600">Contractor<select className={fieldClass} value={head.party_id} onChange={e => setHead({ ...head, party_id: e.target.value })} data-testid="deal-party">
              <option value="">Contractor chuniye</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
          </div>
        )}
        {parts.map((p, i) => (
          <div key={i} className="relative">
            <PartFields part={p} services={services} onChange={v => setPart(i, v)} lockMethod={mode === 'edit' && part?.locked} testId={`deal-part-form-${i}`} />
            {mode === 'new' && parts.length > 1 && <button type="button" aria-label="Hissa hatao" className="absolute right-2 top-2 text-slate-400 transition-colors hover:text-rose-600" onClick={() => setParts(list => list.filter((_, j) => j !== i))} data-testid={`deal-part-remove-${i}`}><Trash2 className="h-4 w-4" /></button>}
          </div>
        ))}
        {mode === 'new' && <Button type="button" variant="outline" size="sm" onClick={() => setParts(list => [...list, blankPart()])} data-testid="deal-part-add"><Plus className="mr-1 h-3.5 w-3.5" />Ek aur hissa</Button>}
        {mode !== 'new' && <label className="block text-xs font-bold text-slate-600">{mode === 'edit' ? 'Badlaav ki wajah (zaroori; history me rahegi)' : 'Wajah (optional)'}
          <input className={fieldClass} maxLength={300} value={reason} onChange={e => setReason(e.target.value)} data-testid="deal-reason" /></label>}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
          <p className="text-xs text-slate-500">Kuch delete nahi hota: har badlaav deal ki history me likha jaata hai.</p>
          <div className="flex gap-2">
            <Button type="button" variant="outline" onClick={onClose} data-testid="deal-close">Band karo</Button>
            <Button type="button" onClick={save} disabled={busy || !ready} className="bg-slate-900 text-white hover:bg-slate-800" data-testid="deal-save">
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-1 h-4 w-4" />Save</>}</Button>
          </div>
        </div>
      </div>
    </ReportModal>
  );
};
