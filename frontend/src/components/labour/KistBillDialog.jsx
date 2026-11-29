import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Loader2, Receipt } from 'lucide-react';
import { toast } from 'sonner';
import { ReportModal } from '../ReportModal';
import { Button } from '../ui/button';
import { SumTile } from '../budget/budgetKit';
import { formatCurrency } from '../../services/api';
import { errText, fieldClass, lrApi } from './lrKit';
import { todayIST } from '../../utils/istDate';

const GST = [0, 5, 12, 18, 28];
const blank = () => ({ site_id: '', party_id: '', part_id: '', amount: '', bill_date: todayIST(), gst_percent: 0, contractor_bill_no: '', remarks: '' });
const Pick = ({ label, children }) => <label className="space-y-1 text-xs font-bold uppercase tracking-wide text-slate-500"><span>{label}</span>{children}</label>;

// "Fixed deal ki kist": an installment bill of a Fixed part. All installments together never pass the part's Fixed amount.
export const KistBillDialog = ({ open, preset, sites, contractors, onClose, onDone }) => {
  const [form, setForm] = useState(blank);
  const [deal, setDeal] = useState(null);
  const [loading, setLoading] = useState(false);
  const [asking, setAsking] = useState(false);
  const [saving, setSaving] = useState(false);
  const [made, setMade] = useState(null);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  useEffect(() => { if (open) { setMade(null); setAsking(false); setForm({ ...blank(), ...(preset || {}) }); } }, [open, preset]);
  useEffect(() => {
    if (!open || !form.site_id || !form.party_id) { setDeal(null); return; }
    setLoading(true);
    lrApi.deals({ site_id: form.site_id, party_id: form.party_id }).then(d => setDeal(d.deals?.[0] || null))
      .catch(e => toast.error(errText(e, 'Deal load nahi hua'))).finally(() => setLoading(false));
  }, [open, form.site_id, form.party_id]);
  const parts = (deal?.parts || []).filter(p => p.method === 'fixed' && p.status === 'open');
  const part = parts.find(p => p.id === form.part_id);
  const amount = +form.amount || 0;
  const gst = Math.round(amount * Number(form.gst_percent)) / 100;
  const over = Boolean(part) && amount > part.balance + 0.004;
  const ready = Boolean(part) && amount > 0 && !over && Boolean(form.bill_date);
  const names = { party: contractors.find(c => c.id === form.party_id)?.name || '', site: sites.find(s => s.id === form.site_id)?.name || '' };
  const save = async () => {
    setSaving(true);
    try {
      const d = await lrApi.kistBill({ deal_id: deal.id, part_id: part.id, amount, bill_date: form.bill_date, gst_percent: Number(form.gst_percent),
        contractor_bill_no: form.contractor_bill_no, remarks: form.remarks });
      toast.success(d.message); setMade(d.bill); onDone();
    } catch (e) { toast.error(errText(e, 'Kist ka bill nahi bana')); setAsking(false); } finally { setSaving(false); }
  };
  return (
    <ReportModal open={open} onClose={onClose} title="Fixed deal ki kist" subtitle="Fixed hisse ka bill kist me: site, contractor aur hissa chuniye" size="xl" testId="kist-modal">
      {made ? (
        <div className="space-y-4 p-6 text-center" data-testid="kist-done">
          <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-600" />
          <p className="text-lg font-black text-slate-900">{made.bill_no} ban gaya · {formatCurrency(made.grand_total)}</p>
          <p className="text-sm text-slate-600" data-testid="kist-done-balance">Hissa &quot;{made.deal_part_name}&quot;: Fixed {formatCurrency(made.kist?.fixed_amount)} · ab tak ka bill {formatCurrency(made.kist?.billed)} · baaki {formatCurrency(made.kist?.balance)}. Bill ab Checking me hai; payment aaj jaise.</p>
          <div className="flex justify-center gap-2">
            <Button asChild className="bg-slate-900 text-white hover:bg-slate-800"><Link to={`/bills/${made.id}`} data-testid="kist-open-bill">Bill dekho</Link></Button>
            <Button variant="outline" onClick={onClose} data-testid="kist-close">Band karo</Button>
          </div>
        </div>
      ) : (
        <div className="space-y-4 overflow-y-auto p-5">
          <div className="grid gap-3 sm:grid-cols-3">
            <Pick label="Site"><select className={fieldClass} value={form.site_id} onChange={e => set({ site_id: e.target.value, part_id: '' })} data-testid="kist-site"><option value="">Site chuniye</option>{sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></Pick>
            <Pick label="Contractor"><select className={fieldClass} value={form.party_id} onChange={e => set({ party_id: e.target.value, part_id: '' })} data-testid="kist-party"><option value="">Contractor chuniye</option>{contractors.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Pick>
            <Pick label="Hissa (Fixed)"><select className={fieldClass} disabled={!parts.length} value={form.part_id} onChange={e => set({ part_id: e.target.value })} data-testid="kist-part"><option value="">Hissa chuniye</option>{parts.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Pick>
          </div>
          {loading ? <Loader2 className="mx-auto h-6 w-6 animate-spin text-amber-600" />
            : !form.site_id || !form.party_id ? <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-600" data-testid="kist-hint">Pehle site aur contractor chuniye.</p>
            : !parts.length ? <p className="rounded-xl bg-amber-50 p-4 text-sm text-amber-800" data-testid="kist-empty">Is site aur contractor ke deal me koi chalu Fixed hissa nahi hai.</p>
            : part && (
              <div className="grid grid-cols-3 gap-3" data-testid="kist-position">
                <SumTile label="Fixed rakam" value={formatCurrency(part.fixed_amount)} testId="kist-fixed" />
                <SumTile label="Ab tak ka bill" value={formatCurrency(part.billed)} tone="green" testId="kist-billed" />
                <SumTile label="Baaki" value={formatCurrency(part.balance)} tone="red" testId="kist-balance" />
              </div>
            )}
          <div className="grid gap-3 sm:grid-cols-3">
            <Pick label="Kist ki rakam"><input type="number" min="0" step="any" className={fieldClass} value={form.amount} onChange={e => set({ amount: e.target.value })} data-testid="kist-amount" /></Pick>
            <Pick label="Bill ki tareekh"><input type="date" className={fieldClass} max={todayIST()} value={form.bill_date} onChange={e => set({ bill_date: e.target.value })} data-testid="kist-date" /></Pick>
            <Pick label="GST %"><select className={fieldClass} value={form.gst_percent} onChange={e => set({ gst_percent: e.target.value })} data-testid="kist-gst">{GST.map(g => <option key={g} value={g}>{g}%</option>)}</select></Pick>
            <Pick label="Contractor ka bill no (optional)"><input className={fieldClass} maxLength={60} value={form.contractor_bill_no} onChange={e => set({ contractor_bill_no: e.target.value })} data-testid="kist-bill-no" /></Pick>
            <div className="sm:col-span-2"><Pick label="Remarks (optional)"><input className={fieldClass} maxLength={500} value={form.remarks} onChange={e => set({ remarks: e.target.value })} data-testid="kist-remarks" /></Pick></div>
          </div>
          {over && <p className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700" data-testid="kist-over">Kist baaki rakam ({formatCurrency(part.balance)}) se zyada nahi ho sakti.</p>}
          {asking && ready && (
            <div className="space-y-2 rounded-xl border border-emerald-300 bg-emerald-50 p-4" data-testid="kist-confirm">
              <p className="text-sm text-emerald-900"><b>{formatCurrency(amount)}</b>{gst > 0 && <> + GST {formatCurrency(gst)} = <b>{formatCurrency(amount + gst)}</b></>} ka bill banega: <b>{names.party}</b>, {names.site}, hissa &quot;{part.name}&quot;.
                Iske baad is hisse ki baaki rakam <b>{formatCurrency(part.balance - amount)}</b> rahegi. Bill Checking me jayega aur contractor ka baaki banega.</p>
              <div className="flex gap-2">
                <Button onClick={save} disabled={saving} data-access-permission="finance.bill.create" className="bg-emerald-700 text-white hover:bg-emerald-800" data-testid="kist-yes">{saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : null}Haan, bill banao</Button>
                <Button variant="outline" onClick={() => setAsking(false)} disabled={saving} data-testid="kist-no">Wapas</Button>
              </div>
            </div>
          )}
          {!asking && (
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
              <p className="text-sm text-slate-600" data-testid="kist-total">Kist {formatCurrency(amount)}{gst > 0 && <> + GST {formatCurrency(gst)}</>} = <span className="text-lg font-black text-slate-900">{formatCurrency(amount + gst)}</span></p>
              <Button onClick={() => setAsking(true)} disabled={!ready} className="bg-emerald-700 text-white hover:bg-emerald-800" data-testid="kist-save"><Receipt className="mr-2 h-4 w-4" />Kist ka bill banao</Button>
            </div>
          )}
        </div>
      )}
    </ReportModal>
  );
};
