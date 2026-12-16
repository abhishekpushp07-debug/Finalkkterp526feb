import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Loader2, Save, UserPlus, Wallet } from 'lucide-react';
import { toast } from 'sonner';
import { useSite, siteLabel } from '../../context/SiteContext';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Switch } from '../ui/switch';
import { Textarea } from '../ui/textarea';
import { SearchPick } from './SearchPick';
import { OfficerDialog } from './OfficerQuickAdd';
import { FormPhotos, useFormPhotos } from '../documents/FormPhotos';
import { EntryDocuments } from '../documents/EntryDocuments';
import { cashText, errText, PC, pcApi } from './pcKit';

const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
const fromEntry = e => ({ site_id: e?.site_id || '', officer_id: e?.officer_id || '', pc_date: e?.pc_date || today(), amount: e?.amount ? String(e.amount) : '',
  given_by: e?.given_by || '', is_cash: e ? Boolean(e.is_cash) : true, remarks: e?.remarks || '', reason: '' });

// PC form: Site → Person → Date → Amount → Given by → Paid from → Remarks. Har nayi PC Factory Cash Wallet se kat'ti hai; purani entry sirf record hai.
export const PcEntryForm = ({ entry }) => {
  const fromWallet = !entry || Boolean(entry.factory_cash);
  const navigate = useNavigate();
  const { sites } = useSite();
  const [form, setForm] = useState(() => fromEntry(entry));
  const [officers, setOfficers] = useState([]);
  const [canAdd, setCanAdd] = useState(false);
  const [adding, setAdding] = useState(null);
  const [saving, setSaving] = useState(false);
  const photos = useFormPhotos();
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));

  const loadOfficers = useCallback(() => pcApi.officers().then(d => { setOfficers(d.officers || []); setCanAdd(Boolean(d.rights?.create)); })
    .catch(e => toast.error(errText(e, 'Govt Officers ki list load nahi hui'))), []);
  useEffect(() => { loadOfficers(); }, [loadOfficers]);

  const siteOptions = useMemo(() => (sites || []).map(s => ({ id: s.id, label: siteLabel(s) })), [sites]);
  const officerOptions = useMemo(() => {
    const list = officers.map(o => ({ id: o.id, label: o.name, sub: [o.designation, o.department].filter(Boolean).join(' · ') }));
    return entry && !list.some(o => o.id === entry.officer_id) ? [...list, { id: entry.officer_id, label: entry.officer_name, sub: 'List me band hai' }] : list;
  }, [officers, entry]);

  const submit = async e => {
    e.preventDefault();
    if (!form.site_id) { toast.error('Site chuniye'); return; }
    if (!form.officer_id) { toast.error('Person chuniye: Govt Officers ki list se'); return; }
    if (!(Number(form.amount) > 0)) { toast.error('Amount zero se zyada likhiye'); return; }
    if (entry && form.reason.trim().length < 3) { toast.error('Badalne ki wajah likhiye'); return; }
    setSaving(true);
    try {
      const res = await pcApi.saveEntry({ ...form, amount: Number(form.amount), given_by: form.given_by.trim(), remarks: form.remarks.trim(), reason: form.reason.trim() }, entry?.id);
      if (!entry) await photos.saveTo('pc_entries', res.entry?.id);
      toast.success(res.message);
      navigate('/pc');
    } catch (err) { toast.error(errText(err, 'PC entry save nahi hui')); }
    finally { setSaving(false); }
  };

  return (
    <form onSubmit={submit} data-access-permission={entry ? PC.edit : PC.create} className="space-y-5" data-testid="pc-entry-form">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <div className="space-y-1.5"><Label>Site *</Label>
            <SearchPick value={form.site_id} options={siteOptions} onChange={v => set('site_id', v)} placeholder="Site chuniye" searchHint="Site ka naam likhiye..." testId="pc-site" /></div>
          <div className="space-y-1.5"><Label>Person (Govt Officer) *</Label>
            <SearchPick value={form.officer_id} options={officerOptions} onChange={v => set('officer_id', v)} placeholder="Officer chuniye" searchHint="Officer ka naam likhiye..."
              emptyText="Is naam ka officer list me nahi hai" testId="pc-officer"
              footer={canAdd ? ({ query, close }) => (
                <button type="button" data-access-permission={PC.create} onClick={() => { close(); setAdding(query || ''); }} data-testid="pc-officer-add"
                  className="flex w-full items-center justify-center gap-2 rounded-lg bg-teal-50 px-3 py-2 text-sm font-bold text-teal-800 hover:bg-teal-100">
                  <UserPlus className="h-4 w-4" />Naya officer jodo{query ? `: "${query}"` : ''}
                </button>
              ) : null} /></div>
          <div className="space-y-1.5"><Label>Date *</Label>
            <Input type="date" entry max={today()} value={form.pc_date} onChange={e => set('pc_date', e.target.value)} className="h-11" data-testid="pc-date" required /></div>
          <div className="space-y-1.5"><Label>Amount *</Label>
            <div className="relative"><span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500">₹</span>
              <Input type="number" min="0.01" step="0.01" inputMode="decimal" value={form.amount} onChange={e => set('amount', e.target.value)}
                className="h-11 !pl-8 text-lg font-bold tabular-nums" data-testid="pc-amount" /></div></div>
          <div className="space-y-1.5"><Label>Given by</Label>
            <Input value={form.given_by} maxLength={120} onChange={e => set('given_by', e.target.value)} placeholder="Kisne diya (naam likhiye)" className="h-11" data-testid="pc-given-by" /></div>
          {fromWallet ? (
            <div className="space-y-1.5"><Label>Paid from</Label>
              <div className="flex h-11 items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 text-sm font-bold text-emerald-800" data-testid="pc-paid-from">
                <Wallet className="h-4 w-4" />Factory Cash Wallet
              </div></div>
          ) : (
            <div className="space-y-1.5"><Label>Cash</Label>
              <div className="flex h-11 items-center justify-between rounded-lg border border-slate-300 bg-white px-3">
                <span className={`text-sm font-bold ${form.is_cash ? 'text-emerald-700' : 'text-slate-600'}`} data-testid="pc-cash-label">{cashText(form.is_cash)}</span>
                <Switch checked={form.is_cash} onCheckedChange={v => set('is_cash', v)} data-testid="pc-cash-switch" aria-label="Cash" />
              </div></div>
          )}
          <div className="space-y-1.5 md:col-span-2"><Label>Remarks</Label>
            <Textarea rows={3} maxLength={500} value={form.remarks} onChange={e => set('remarks', e.target.value)} placeholder="Kis kaam ke liye..." data-testid="pc-remarks" /></div>
          {entry && <div className="space-y-1.5 md:col-span-2"><Label>Badalne ki wajah *</Label>
            <Input value={form.reason} maxLength={300} onChange={e => set('reason', e.target.value)} placeholder="Jaise: rakam galat likhi thi" className="h-11" data-testid="pc-edit-reason" />
            <p className="text-xs text-slate-500">Badalne ke baad entry wapas Unchecked ho jayegi aur dobara check hogi.</p></div>}
        </div>
        <p className="mt-5 rounded-lg bg-stone-100 px-3 py-2 text-xs text-stone-600" data-testid="pc-form-note">
          {fromWallet ? 'Yeh PC Factory Cash Wallet se kat\'ti hai. Wallet me paisa kam ho to entry save nahi hogi.' : 'Yeh purani PC entry sirf record hai; kisi wallet ya bank ka balance nahi ghatati.'}
          {' '}Save hote hi yeh site ke PC tab me gin li jati hai aur Checking me jati hai.
        </p>
      </div>
      <div data-testid="pc-photos">
        {entry ? <EntryDocuments module="pc_entries" entityId={entry.id} title="Parchi / Photos" /> : <FormPhotos photos={photos} siteId={form.site_id} />}
      </div>
      <div className="flex items-center justify-end gap-3">
        <Button type="button" variant="outline" onClick={() => navigate('/pc')} data-testid="pc-form-cancel">Cancel</Button>
        <Button type="submit" disabled={saving} className="h-11 rounded-full bg-teal-700 px-6 text-white hover:bg-teal-800" data-testid="pc-form-save">
          {saving ? <Loader2 className="h-5 w-5 animate-spin" /> : <><Save className="mr-2 h-5 w-5" />{entry ? 'Badlav save karo' : 'PC save karo'}</>}
        </Button>
      </div>
      <OfficerDialog open={adding !== null} startName={adding || ''} onClose={() => setAdding(null)}
        onSaved={officer => { setAdding(null); loadOfficers().then(() => set('officer_id', officer.id)); }} />
    </form>
  );
};
