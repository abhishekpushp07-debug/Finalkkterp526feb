import React, { useState } from 'react';
import { Loader2, UserPlus } from 'lucide-react';
import { toast } from 'sonner';
import { partyAPI } from '../../services/api';
import { cleanPan, panError } from '../parties/panRule';
import { Button } from '../ui/button';
import { Input } from '../ui/input';

// A person who lends (cash or bank) is a Lender party; added here it is saved in Parties too.
export const NewLenderInline = ({ onCreated }) => {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [pan, setPan] = useState('');
  const [saving, setSaving] = useState(false);
  const save = async () => {
    if (!name.trim()) { toast.error('Lender ka naam likhiye'); return; }
    if (panError(pan)) { toast.error(panError(pan)); return; }
    setSaving(true);
    try {
      const res = await partyAPI.createParty({ party_type: 'lender', name: name.trim(), phone: phone.trim(), pan: pan || null, opening_balance: 0,
        opening_balance_type: 'cr', item_category_ids: [], bank_accounts: [] });
      toast.success(`${res.data.party.name} lender jud gaya`);
      onCreated(res.data.party);
      setOpen(false); setName(''); setPhone(''); setPan('');
    } catch (e) {
      const detail = e.response?.data?.detail;
      toast.error(typeof detail === 'string' ? detail : 'Lender nahi jud paya');
    } finally { setSaving(false); }
  };
  if (!open) return (
    <Button type="button" variant="outline" size="sm" className="mt-2 rounded-xl" onClick={() => setOpen(true)} data-testid="loan-new-lender-open">
      <UserPlus className="w-4 h-4 mr-1.5" />Naya lender jodo
    </Button>
  );
  return (
    <div className="mt-2 rounded-xl border border-teal-200 bg-teal-50/60 p-3 space-y-2" data-testid="loan-new-lender-form">
      <Input value={name} onChange={e => setName(e.target.value)} placeholder="Naam (jaise Ramesh Kumar)" className="rounded-xl bg-white" data-testid="loan-new-lender-name" />
      <Input value={phone} onChange={e => setPhone(e.target.value)} placeholder="Phone (optional)" inputMode="numeric" className="rounded-xl bg-white" data-testid="loan-new-lender-phone" />
      <Input value={pan} onChange={e => setPan(cleanPan(e.target.value))} placeholder="PAN (optional · ABCDE1234F)" maxLength={12} autoCapitalize="characters" className="rounded-xl bg-white" data-testid="loan-new-lender-pan" />
      <div className="flex gap-2 justify-end">
        <Button type="button" variant="ghost" size="sm" disabled={saving} onClick={() => setOpen(false)} data-testid="loan-new-lender-cancel">Cancel</Button>
        <Button type="button" size="sm" disabled={saving} onClick={save} className="bg-teal-600 hover:bg-teal-700 text-white" data-testid="loan-new-lender-save">
          {saving && <Loader2 className="w-4 h-4 mr-1.5 animate-spin" />}Lender jodo
        </Button>
      </div>
    </div>
  );
};
