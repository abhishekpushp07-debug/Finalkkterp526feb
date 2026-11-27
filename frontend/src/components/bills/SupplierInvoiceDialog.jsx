import React, { useEffect, useMemo, useState } from 'react';
import { Layers, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { ReportModal } from '../ReportModal';
import { Button } from '../ui/button';
import { formatCurrency, invoiceGroupAPI } from '../../services/api';
import { InvoiceChallanPicker } from './InvoiceChallanPicker';
import { InvoiceGroupDone } from './InvoiceGroupDone';

const today = () => {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
};
const field = 'h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm outline-none transition-colors focus:border-sky-500';
const errText = (e, fallback) => (typeof e?.response?.data?.detail === 'string' && e.response.data.detail) || fallback;
const Pick = ({ label, children }) => <label className="space-y-1 text-xs font-bold uppercase tracking-wide text-slate-500"><span>{label}</span>{children}</label>;
const blank = () => ({ party_id: '', supplier_invoice_no: '', bill_date: today(), due_date: '', remarks: '' });

// One supplier invoice covering many challans, from any site: one bill per challan, saved together.
export const SupplierInvoiceDialog = ({ open, onClose, onDone }) => {
  const [form, setForm] = useState(blank);
  const [suppliers, setSuppliers] = useState([]);
  const [rows, setRows] = useState([]);
  const [chosen, setChosen] = useState(new Set());
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [made, setMade] = useState(null);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  useEffect(() => {
    if (!open) return;
    setMade(null); setForm(blank()); setChosen(new Set());
    invoiceGroupAPI.openChallans().then(r => setSuppliers(r.data.suppliers || [])).catch(e => toast.error(errText(e, 'Suppliers load nahi hue')));
  }, [open]);
  useEffect(() => {
    if (!open || !form.party_id) { setRows([]); return; }
    setLoading(true);
    invoiceGroupAPI.openChallans({ party_id: form.party_id })
      .then(r => { setRows(r.data.challans || []); setChosen(new Set()); })
      .catch(e => toast.error(errText(e, 'Challan load nahi hue')))
      .finally(() => setLoading(false));
  }, [open, form.party_id]);
  const picked = useMemo(() => rows.filter(r => chosen.has(r.id)), [rows, chosen]);
  const total = picked.reduce((s, r) => s + (r.remaining_amount || 0), 0);
  const siteCount = new Set(picked.map(r => r.site_id)).size;
  const late = picked.some(r => r.challan_date > form.bill_date);
  const toggle = id => setChosen(c => { const n = new Set(c); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const all = () => setChosen(c => (c.size === rows.length ? new Set() : new Set(rows.map(r => r.id))));
  const save = async () => {
    setSaving(true);
    try {
      const { data } = await invoiceGroupAPI.create({ ...form, due_date: form.due_date || null, challan_ids: picked.map(r => r.id) });
      toast.success(data.message); setMade(data); onDone?.();
    } catch (e) { toast.error(errText(e, 'Invoice nahi bana')); } finally { setSaving(false); }
  };
  const ready = picked.length && form.supplier_invoice_no.trim() && !late && !(form.due_date && form.due_date < form.bill_date);
  return (
    <ReportModal open={open} onClose={onClose} title="Ek invoice, kai challan" subtitle="Ek supplier: kisi bhi site ke bina bill wale challan chuniye" size="xl" testId="si-modal">
      {made ? <InvoiceGroupDone made={made} onClose={onClose} /> : (
        <div className="space-y-4 p-5">
          <div className="grid gap-3 sm:grid-cols-3">
            <Pick label="Supplier"><select className={field} value={form.party_id} onChange={e => set({ party_id: e.target.value })} data-testid="si-party">
              <option value="">Supplier chuniye</option>
              {suppliers.map(s => <option key={s.party_id} value={s.party_id}>{s.party_name} · {s.challans} challan</option>)}
            </select></Pick>
            <Pick label="Supplier invoice no *"><input className={field} maxLength={60} value={form.supplier_invoice_no} onChange={e => set({ supplier_invoice_no: e.target.value })} data-testid="si-invoice-no" /></Pick>
            <Pick label="Bill ki tareekh"><input type="date" className={field} max={today()} value={form.bill_date} onChange={e => set({ bill_date: e.target.value })} data-testid="si-date" /></Pick>
          </div>
          {loading ? <Loader2 className="mx-auto h-6 w-6 animate-spin text-sky-600" />
            : !form.party_id ? <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-600" data-testid="si-hint">{suppliers.length ? 'Pehle supplier chuniye. Sirf approve hue, bina bill wale challan dikhenge.' : 'Abhi kisi supplier ka bina bill wala (approved) challan nahi hai.'}</p>
            : rows.length ? <InvoiceChallanPicker rows={rows} chosen={chosen} onToggle={toggle} onAll={all} />
            : <p className="rounded-xl bg-amber-50 p-4 text-sm text-amber-800" data-testid="si-empty">Is supplier ka koi bina bill wala challan nahi hai.</p>}
          <div className="grid gap-3 sm:grid-cols-2">
            <Pick label="Due date (optional)"><input type="date" className={field} min={form.bill_date} value={form.due_date} onChange={e => set({ due_date: e.target.value })} data-testid="si-due-date" /></Pick>
            <Pick label="Remarks (optional)"><input className={field} maxLength={500} value={form.remarks} onChange={e => set({ remarks: e.target.value })} data-testid="si-remarks" /></Pick>
          </div>
          {late && <p className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700" data-testid="si-late">Kuch chune challan bill ki tareekh ke baad ke hain; tareekh aage kariye.</p>}
          <p className="text-xs text-slate-500">Har challan ka apna bill banega (usi ki site me), sab par yahi invoice number. Ek bhi challan fail hua to koi bill nahi banega.</p>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
            <p className="text-sm text-slate-600" data-testid="si-total">{picked.length} challan · {siteCount} site = <span className="text-lg font-black text-slate-900">{formatCurrency(total)}</span></p>
            <Button onClick={save} disabled={saving || !ready} className="bg-sky-700 text-white hover:bg-sky-800" data-testid="si-save">
              {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Layers className="mr-2 h-4 w-4" />}Invoice banao ({picked.length})
            </Button>
          </div>
        </div>
      )}
    </ReportModal>
  );
};
