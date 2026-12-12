import React, { useEffect, useRef, useState } from 'react';
import { Landmark, Plus, Trash2, Star, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Checkbox } from '../ui/checkbox';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../ui/dialog';
import { partyAPI } from '../../services/api';

const KEYS = ['banking_name', 'bank_name', 'account_no', 'ifsc', 'branch'];
const FIELDS = [
  ['banking_name', 'Banking naam *', 'Bank me account jis naam se hai'],
  ['bank_name', 'Bank *', 'jaise SBI, HDFC'],
  ['account_no', 'Account no. *', 'Account number'],
  ['ifsc', 'IFSC', 'jaise HDFC0001234'],
  ['branch', 'Branch', 'Branch ka naam'],
];

export const partyBankLabel = a => `${a.banking_name || 'Bina naam'} · ${a.bank_name || 'Bank'} ····${String(a.account_no || '').slice(-4)}`;
export const blankPartyBank = (bankingName = '') => ({ banking_name: bankingName, bank_name: '', account_no: '', ifsc: '', branch: '', is_main: false, active: true });

// A party saved before several accounts were allowed shows its one old account.
export const partyBanksOf = party => party.bank_accounts ?? (party.bank_account_no
  ? [{ id: 'main', banking_name: party.name || '', bank_name: party.bank_name || '', account_no: party.bank_account_no, ifsc: party.bank_ifsc || '', branch: '', is_main: true, active: true }]
  : []);

const clean = a => ({ banking_name: String(a.banking_name || '').trim(), bank_name: String(a.bank_name || '').trim(), account_no: String(a.account_no || '').trim(),
  ifsc: String(a.ifsc || '').trim() || null, branch: String(a.branch || '').trim() || null, is_main: Boolean(a.is_main) });
// Rows left completely empty are not sent.
export const partyBanksToSend = rows => rows.filter(a => KEYS.some(k => String(a[k] || '').trim() && !(k === 'banking_name' && !a.account_no && !a.bank_name)))
  .map(a => ({ ...clean(a), ...(a.id ? { id: a.id } : {}), active: a.active !== false }));

const BankFields = ({ row, onChange, testId }) => (
  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
    {FIELDS.map(([key, label, hint]) => (
      <div key={key} className={`space-y-1 ${key === 'banking_name' ? 'sm:col-span-2' : ''}`}>
        <Label className="text-xs text-slate-600">{label}</Label>
        <Input value={row[key] || ''} placeholder={hint} data-testid={`${testId}-${key}`}
          onChange={e => onChange({ ...row, [key]: key === 'ifsc' ? e.target.value.toUpperCase() : e.target.value })} />
      </div>
    ))}
  </div>
);

export const PartyBankEditor = ({ value, onChange, partyName, testId = 'party-banks' }) => {
  const setRow = (i, row) => onChange(value.map((a, idx) => (idx === i ? row : a)));
  const makeMain = i => onChange(value.map((a, idx) => ({ ...a, is_main: idx === i })));
  const remove = i => {
    const rest = value.filter((_, idx) => idx !== i);
    onChange(rest.some(a => a.is_main) ? rest : rest.map((a, idx) => ({ ...a, is_main: idx === 0 })));
  };
  const add = () => onChange([...value, { ...blankPartyBank(partyName), is_main: !value.length }]);
  return (
    <div className="space-y-3" data-testid={testId}>
      <div>
        <p className="flex items-center gap-2 text-sm font-medium text-slate-700"><Landmark className="h-4 w-4 text-slate-500" />Bank accounts</p>
        <p className="text-xs text-slate-500">Ek party ke kai account ho sakte hain. Jo "Main" hai woh Payment aur Bill me apne aap chun liya jata hai.</p>
      </div>
      {value.map((row, i) => (
        <div key={row.id || `new-${i}`} data-testid={`${testId}-row-${i}`}
          className={`rounded-xl border p-3 transition-colors ${row.is_main ? 'border-emerald-300 bg-emerald-50/60' : 'border-slate-200 bg-white'}`}>
          <div className="mb-2 flex items-center justify-between gap-2">
            {row.is_main
              ? <span className="inline-flex items-center gap-1 rounded-full bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white" data-testid={`${testId}-main-${i}`}><Star className="h-3 w-3" />Main account</span>
              : <button type="button" onClick={() => makeMain(i)} data-testid={`${testId}-make-main-${i}`}
                  className="rounded-full border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 transition-colors hover:border-emerald-500 hover:text-emerald-700">Isko main banao</button>}
            <button type="button" onClick={() => remove(i)} aria-label="Yeh account hatao" data-testid={`${testId}-remove-${i}`}
              className="rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-red-50 hover:text-red-600"><Trash2 className="h-4 w-4" /></button>
          </div>
          <BankFields row={row} onChange={next => setRow(i, next)} testId={`${testId}-${i}`} />
        </div>
      ))}
      <Button type="button" variant="outline" onClick={add} data-testid={`${testId}-add`}
        className="h-10 w-full border-2 border-dashed border-slate-300 font-semibold text-slate-700 transition-colors hover:border-blue-500 hover:text-blue-700">
        <Plus className="mr-2 h-4 w-4" />{value.length ? 'Ek aur bank account jodo' : 'Bank account jodo'}
      </Button>
    </div>
  );
};

// Plan 12 Dec A6: a picker shows only the last 4 digits; the full number is on the saved entry's own detail.
const lastFour = rows => rows.map(a => ({ ...a, account_no: `••${String(a.account_no || '').slice(-4)}` }));

// Optional dropdown on Payment / Bill: the party's accounts from Parties Master, with "Naya" to add one more on the spot.
// `holdNew`: the new account is handed to the form (saved with it) instead of being saved at once.
export const PartyBankSelect = ({ partyId, partyName, value, onChange, kept, autoMain = false, holdNew, label = 'Party ka bank account', testId = 'party-bank' }) => {
  const [accounts, setAccounts] = useState(null);
  const [draft, setDraft] = useState(null);
  const [saving, setSaving] = useState(false);
  const latest = useRef({ value, onChange });
  latest.current = { value, onChange };

  useEffect(() => {
    setAccounts(null);
    if (!partyId) return undefined;
    let alive = true;
    partyAPI.getPayAccounts(partyId).then(res => {
      if (!alive) return;
      const rows = lastFour(res.data.accounts || []);
      setAccounts(rows);
      const main = rows.find(a => a.is_main);
      if (autoMain && main && !latest.current.value) latest.current.onChange(main.id);
    }).catch(() => alive && setAccounts([]));
    return () => { alive = false; };
  }, [partyId]); // eslint-disable-line react-hooks/exhaustive-deps

  const save = async () => {
    if (holdNew) { holdNew(clean(draft)); setDraft(null); return; }
    setSaving(true);
    try {
      const res = await partyAPI.addBankAccount(partyId, clean(draft));
      setAccounts(lastFour(res.data.accounts || []));
      onChange(res.data.account.id);
      toast.success(res.data.message);
      setDraft(null);
    } catch (e) {
      const detail = e.response?.data?.detail;
      toast.error(typeof detail === 'string' ? detail : 'Bank account nahi juda. Details dobara dekhiye.');
    } finally { setSaving(false); }
  };

  if (!partyId) return null;
  const options = [...(accounts || [])];
  if (kept?.id && value === kept.id && !options.some(a => a.id === kept.id)) options.push(kept);
  const chosen = options.find(a => a.id === value);
  return (
    <div className="space-y-2" data-testid={`${testId}-field`}>
      <Label>{label} <span className="text-xs font-normal text-slate-400">(optional)</span></Label>
      <div className="flex gap-2">
        <Select value={value && chosen ? value : 'none'} onValueChange={v => v && onChange(v === 'none' ? '' : v)} disabled={accounts === null}>
          <SelectTrigger data-testid={testId} className="min-w-0 flex-1"><SelectValue placeholder="Account chuniye" /></SelectTrigger>
          <SelectContent>
            <SelectItem value="none" data-testid={`${testId}-option-none`}>-- Koi nahi --</SelectItem>
            {options.map(a => <SelectItem key={a.id} value={a.id} data-testid={`${testId}-option-${a.id}`}>{partyBankLabel(a)}{a.is_main ? ' (Main)' : ''}</SelectItem>)}
          </SelectContent>
        </Select>
        <Button type="button" variant="outline" onClick={() => setDraft({ ...blankPartyBank(partyName), is_main: !(accounts || []).length })}
          data-testid={`${testId}-add`} className="shrink-0"><Plus className="mr-1 h-4 w-4" />Naya</Button>
      </div>
      {chosen && <p className="break-words text-xs text-slate-600" data-testid={`${testId}-chosen`}>{chosen.banking_name} · {chosen.bank_name} · A/c {chosen.account_no}{chosen.ifsc ? ` · IFSC ${chosen.ifsc}` : ''}</p>}
      {accounts?.length === 0 && <p className="text-xs text-slate-500" data-testid={`${testId}-empty`}>Is party ka koi bank account Parties Master me nahi hai.</p>}
      <Dialog open={Boolean(draft)} onOpenChange={open => !open && setDraft(null)}>
        <DialogContent className="max-w-md" data-testid={`${testId}-add-dialog`}>
          <DialogHeader><DialogTitle>{partyName ? `${partyName} ka naya bank account` : 'Party ka naya bank account'}</DialogTitle></DialogHeader>
          {draft && <BankFields row={draft} onChange={setDraft} testId={`${testId}-new`} />}
          {draft && (
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <Checkbox checked={draft.is_main} onCheckedChange={v => setDraft({ ...draft, is_main: Boolean(v) })} data-testid={`${testId}-new-main`} />
              Isko main account banao
            </label>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setDraft(null)} data-testid={`${testId}-new-cancel`}>Cancel</Button>
            <Button type="button" onClick={save} disabled={saving} data-testid={`${testId}-new-save`} className="bg-blue-600 text-white hover:bg-blue-700">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Account jodo'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export const PartyBankCard = ({ bank, title = 'Party ka bank account', testId = 'party-bank-card' }) => (bank ? (
  <div className="glass-card p-4" data-testid={testId}>
    <div className="mb-1 flex items-center gap-2 text-sm text-slate-500"><Landmark className="h-4 w-4" />{title}</div>
    <p className="break-words font-semibold text-slate-800" data-testid={`${testId}-name`}>{bank.banking_name || '-'}</p>
    <p className="break-all text-xs text-slate-600" data-testid={`${testId}-account`}>{bank.bank_name} · A/c {bank.account_no}{bank.ifsc ? ` · IFSC ${bank.ifsc}` : ''}</p>
  </div>
) : null);
