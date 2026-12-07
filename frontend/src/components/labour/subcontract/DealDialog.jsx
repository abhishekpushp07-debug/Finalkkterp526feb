import React, { useEffect, useState } from 'react';
import { Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { ReportModal } from '../../ReportModal';
import { Button } from '../../ui/button';
import { errText, fieldClass } from '../lrKit';
import { scApi } from './scKit';

const Field = ({ label, children }) => <label className="block text-xs font-bold text-slate-600">{label}{children}</label>;

// C2: a deal = one contractor at one site with its own name (Painting, Poori building...). Stages are added after saving.
export const DealDialog = ({ mode, deal, siteId, contractors, onClose, onSaved }) => {
  const [form, setForm] = useState({ party_id: '', name: '', note: '', reason: '' });
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (mode) setForm(mode === 'edit' ? { party_id: deal.party_id, name: deal.name, note: deal.note || '', reason: '' } : { party_id: '', name: '', note: '', reason: '' });
  }, [mode, deal]);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  const problem = (mode === 'new' && !form.party_id ? 'Contractor chuniye' : '') || (form.name.trim().length < 2 ? 'Deal ka naam likhiye (jaise Painting, Poori building)' : '')
    || (mode === 'edit' && form.reason.trim().length < 3 ? 'Badlaav ki wajah likhiye' : '');
  const save = async () => {
    setBusy(true);
    try {
      const res = mode === 'new'
        ? await scApi.createDeal({ site_id: siteId, party_id: form.party_id, name: form.name.trim(), note: form.note })
        : await scApi.editDeal(deal.id, { ...(form.name.trim() !== deal.name || deal.kind === 'auto' ? { name: form.name.trim() } : {}), ...(form.note !== (deal.note || '') ? { note: form.note } : {}), reason: form.reason.trim() });
      toast.success(res.message); onSaved(res.deal, mode);
    } catch (e) { toast.error(errText(e, 'Deal save nahi hua')); } finally { setBusy(false); }
  };
  return (
    <ReportModal open={Boolean(mode)} onClose={onClose} title={mode === 'edit' ? (deal?.kind === 'auto' ? 'Deal ko naam do' : 'Deal badlo') : 'Naya deal'} subtitle={mode === 'edit' ? deal?.party_name : 'Ek contractor, ek site, apna naam: phir isme stage jodiye'} size="lg" testId="sc-deal-modal">
      <div className="space-y-4 p-5">
        {mode === 'new' && <Field label="Contractor"><select className={fieldClass} value={form.party_id} onChange={e => set({ party_id: e.target.value })} data-testid="sc-deal-party">
          <option value="">Contractor chuniye</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>}
        <Field label="Deal ka naam"><input className={fieldClass} maxLength={60} value={form.name} placeholder="Painting, Furnishing, Poori building..." onChange={e => set({ name: e.target.value })} data-testid="sc-deal-name" /></Field>
        <Field label="Note (optional)"><input className={fieldClass} maxLength={300} value={form.note} onChange={e => set({ note: e.target.value })} data-testid="sc-deal-note" /></Field>
        {mode === 'edit' && <Field label="Badlaav ki wajah (zaroori; history me rahegi)"><input className={fieldClass} maxLength={300} value={form.reason} onChange={e => set({ reason: e.target.value })} data-testid="sc-deal-reason" /></Field>}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
          <p className="text-xs text-slate-500" data-testid="sc-deal-hint">{problem || (deal?.kind === 'auto' && mode === 'edit' ? 'Save karte hi yeh apne-aap wala deal asli deal ban jayega; agli bina-deal entry ke liye naya bana lega.' : 'Ek contractor ke kai deal ho sakte hain, ek hi Work par bhi.')}</p>
          <div className="flex gap-2">
            <Button type="button" variant="outline" onClick={onClose} data-testid="sc-deal-close">Wapas</Button>
            <Button type="button" onClick={save} disabled={busy || Boolean(problem)} className="bg-slate-900 text-white hover:bg-slate-800" data-testid="sc-deal-save">
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-1 h-4 w-4" />Save</>}</Button>
          </div>
        </div>
      </div>
    </ReportModal>
  );
};
