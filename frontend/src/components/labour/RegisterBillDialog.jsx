import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Loader2, Receipt } from 'lucide-react';
import { toast } from 'sonner';
import { ReportModal } from '../ReportModal';
import { Button } from '../ui/button';
import { formatCurrency, formatDate } from '../../services/api';
import { attendanceText, errText, fieldClass, lrApi, workText } from './lrKit';
import { todayIST } from '../../utils/istDate';

const today = () => todayIST();
const GST = [0, 5, 12, 18, 28];

const Pick = ({ label, children }) => <label className="space-y-1 text-xs font-bold uppercase tracking-wide text-slate-500"><span>{label}</span>{children}</label>;

const EntryPicker = ({ rows, chosen, onToggle, onAll }) => (
  <div className="overflow-hidden rounded-xl border border-slate-200">
    <div className="flex items-center justify-between bg-slate-50 px-3 py-2 text-xs font-bold text-slate-600">
      <label className="flex items-center gap-2"><input type="checkbox" checked={rows.length > 0 && chosen.size === rows.length} onChange={onAll} data-testid="rb-all" />Sab chuno</label>
      <span data-testid="rb-chosen-count">{chosen.size} / {rows.length} chuni</span>
    </div>
    <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
      {rows.map(e => (
        <label key={e.id} className="flex cursor-pointer items-start gap-3 px-3 py-2.5 text-sm transition-colors hover:bg-amber-50/60" data-testid={`rb-entry-${e.id}`}>
          <input type="checkbox" className="mt-1" checked={chosen.has(e.id)} onChange={() => onToggle(e.id)} data-testid={`rb-check-${e.id}`} />
          <span className="min-w-0 flex-1">
            <span className="font-bold text-slate-900">{e.entry_no}</span> <span className="text-slate-500">· {formatDate(e.entry_date)}</span>
            <span className="block truncate text-xs text-slate-600">{e.charge_on === 'both' ? `${e.work_name ? `${e.work_name}: ` : ''}${[attendanceText(e.attendance), workText(e.work)].filter(t => t !== '—').join(' + ')}` : e.charge_on === 'work' ? workText(e.work) : attendanceText(e.attendance)}</span>
          </span>
          <span className="whitespace-nowrap font-black tabular-nums">{formatCurrency(e.total_amount)}</span>
        </label>
      ))}
    </div>
  </div>
);

export const RegisterBillDialog = ({ open, sites, contractors, onClose, onDone }) => {
  const [form, setForm] = useState({ site_id: '', party_id: '', bill_date: today(), gst_percent: 0, contractor_bill_no: '', remarks: '' });
  const [rows, setRows] = useState([]);
  const [chosen, setChosen] = useState(new Set());
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [made, setMade] = useState(null);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  useEffect(() => { if (open) { setMade(null); setChosen(new Set()); } }, [open]);
  useEffect(() => {
    if (!open || !form.site_id || !form.party_id) { setRows([]); return; }
    setLoading(true);
    lrApi.entries({ site_ids: form.site_id, party_id: form.party_id, status: 'active', billed: false })
      .then(d => { setRows([...(d.entries || [])].reverse()); setChosen(new Set()); })
      .catch(e => toast.error(errText(e, 'Entries load nahi hui')))
      .finally(() => setLoading(false));
  }, [open, form.site_id, form.party_id]);
  const picked = useMemo(() => rows.filter(r => chosen.has(r.id)), [rows, chosen]);
  const subtotal = picked.reduce((s, r) => s + (r.total_amount || 0), 0);
  const gst = Math.round(subtotal * Number(form.gst_percent)) / 100;
  const late = picked.some(r => r.entry_date > form.bill_date);
  const toggle = id => setChosen(c => { const n = new Set(c); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const all = () => setChosen(c => (c.size === rows.length ? new Set() : new Set(rows.map(r => r.id))));
  const save = async () => {
    setSaving(true);
    try {
      const d = await lrApi.bill({ ...form, gst_percent: Number(form.gst_percent), entry_ids: picked.map(r => r.id) });
      toast.success(d.message); setMade(d.bill); onDone();
    } catch (e) { toast.error(errText(e, 'Bill nahi bana')); } finally { setSaving(false); }
  };
  return (
    <ReportModal open={open} onClose={onClose} title="Register se bill" subtitle="Ek site, ek contractor: bina bill wali entries chuniye" size="xl" testId="rb-modal">
      {made ? (
        <div className="space-y-4 p-6 text-center" data-testid="rb-done">
          <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-600" />
          <p className="text-lg font-black text-slate-900">{made.bill_no} ban gaya · {formatCurrency(made.grand_total)}</p>
          <p className="text-sm text-slate-600">{made.register_refs.length} entries is bill me band ho gayi. Bill ab Checking me hai; contractor ka kharcha payment par banega.</p>
          <div className="flex justify-center gap-2">
            <Button asChild className="bg-slate-900 text-white hover:bg-slate-800"><Link to={`/bills/${made.id}`} data-testid="rb-open-bill">Bill dekho</Link></Button>
            <Button variant="outline" onClick={onClose} data-testid="rb-close">Band karo</Button>
          </div>
        </div>
      ) : (
        <div className="space-y-4 p-5">
          <div className="grid gap-3 sm:grid-cols-3">
            <Pick label="Site"><select className={fieldClass} value={form.site_id} onChange={e => set({ site_id: e.target.value })} data-testid="rb-site"><option value="">Site chuniye</option>{sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></Pick>
            <Pick label="Contractor"><select className={fieldClass} value={form.party_id} onChange={e => set({ party_id: e.target.value })} data-testid="rb-party"><option value="">Contractor chuniye</option>{contractors.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Pick>
            <Pick label="Bill ki tareekh"><input type="date" className={fieldClass} max={today()} value={form.bill_date} onChange={e => set({ bill_date: e.target.value })} data-testid="rb-date" /></Pick>
          </div>
          {loading ? <Loader2 className="mx-auto h-6 w-6 animate-spin text-amber-600" />
            : !form.site_id || !form.party_id ? <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-600" data-testid="rb-hint">Pehle site aur contractor chuniye.</p>
            : rows.length ? <EntryPicker rows={rows} chosen={chosen} onToggle={toggle} onAll={all} />
            : <p className="rounded-xl bg-amber-50 p-4 text-sm text-amber-800" data-testid="rb-empty">Is site aur contractor ki koi bina bill wali entry nahi hai.</p>}
          <div className="grid gap-3 sm:grid-cols-3">
            <Pick label="GST %"><select className={fieldClass} value={form.gst_percent} onChange={e => set({ gst_percent: e.target.value })} data-testid="rb-gst">{GST.map(g => <option key={g} value={g}>{g}%</option>)}</select></Pick>
            <Pick label="Contractor ka bill no (optional)"><input className={fieldClass} maxLength={60} value={form.contractor_bill_no} onChange={e => set({ contractor_bill_no: e.target.value })} data-testid="rb-bill-no" /></Pick>
            <Pick label="Remarks (optional)"><input className={fieldClass} maxLength={500} value={form.remarks} onChange={e => set({ remarks: e.target.value })} data-testid="rb-remarks" /></Pick>
          </div>
          {late && <p className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700" data-testid="rb-late">Kuch chuni entries bill ki tareekh ke baad ki hain; tareekh aage kariye.</p>}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
            <p className="text-sm text-slate-600" data-testid="rb-total">Rakam {formatCurrency(subtotal)}{gst > 0 && <> + GST {formatCurrency(gst)}</>} = <span className="text-lg font-black text-slate-900">{formatCurrency(subtotal + gst)}</span></p>
            <Button onClick={save} disabled={saving || !picked.length || late} className="bg-emerald-700 text-white hover:bg-emerald-800" data-testid="rb-save">
              {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Receipt className="mr-2 h-4 w-4" />}Bill banao ({picked.length})
            </Button>
          </div>
        </div>
      )}
    </ReportModal>
  );
};
