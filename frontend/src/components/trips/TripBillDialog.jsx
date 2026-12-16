import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Loader2, Receipt } from 'lucide-react';
import { toast } from 'sonner';
import { ReportModal } from '../ReportModal';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { formatCurrency, formatDate } from '../../services/api';
import { todayIST } from '../../utils/istDate';
import { errText, fieldClass } from '../labour/lrKit';
import { linesText } from './tripKit';

const GST = [0, 5, 12, 18];
const Pick = ({ label, children }) => <label className="space-y-1 text-xs font-bold uppercase tracking-wide text-slate-500"><span>{label}</span>{children}</label>;

const TripPicker = ({ book, rows, chosen, onToggle, onAll }) => (
  <div className="overflow-hidden rounded-xl border border-slate-200">
    <div className="flex items-center justify-between bg-slate-50 px-3 py-2 text-xs font-bold text-slate-600">
      <label className="flex items-center gap-2"><input type="checkbox" checked={rows.length > 0 && chosen.size === rows.length} onChange={onAll} data-testid={`${book.bp}-all`} />Sab chuno</label>
      <span data-testid={`${book.bp}-chosen-count`}>{chosen.size} / {rows.length} chuni</span>
    </div>
    <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
      {rows.map(t => (
        <label key={t.id} className="flex cursor-pointer items-start gap-3 px-3 py-2.5 text-sm transition-colors hover:bg-sky-50/60" data-testid={`${book.bp}-trip-${t.id}`}>
          <input type="checkbox" className="mt-1" checked={chosen.has(t.id)} onChange={() => onToggle(t.id)} data-testid={`${book.bp}-check-${t.id}`} />
          <span className="min-w-0 flex-1">
            <span className="font-bold text-slate-900">{t.entry_no}</span> <span className="text-slate-500">· {formatDate(t.entry_date)} · {t.site_name}</span>
            <span className="block truncate text-xs text-slate-600">{book.pick(t)} · {linesText(t.lines)}{t.cut_amount > 0 ? ` · katauti ${formatCurrency(t.cut_amount)}` : ''}</span>
          </span>
          <span className="whitespace-nowrap font-black tabular-nums">{formatCurrency(t.total_amount)}</span>
        </label>
      ))}
    </div>
  </div>);

const Done = ({ book, bills, onClose }) => (
  <div className="space-y-4 p-6 text-center" data-testid={`${book.bp}-done`}>
    <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-600" />
    {bills.map(b => <p key={b.id} className="text-lg font-black text-slate-900">{b.bill_no} ban gaya · {formatCurrency(b.grand_total)} <Link to={`/bills/${b.id}`} className="text-sm font-bold text-sky-700 underline" data-testid={`${book.bp}-open-${b.id}`}>Bill dekho</Link></p>)}
    <p className="text-sm text-slate-600">Chuni {book.ones} is bill me band ho gayi. Bill ab Checking me hai; {book.who.toLowerCase()} ka kharcha payment par banega.</p>
    <Button variant="outline" onClick={onClose} data-testid={`${book.bp}-close`}>Band karo</Button>
  </div>
);

export const UsageBillDialog = ({ book, open, parties, onClose, onDone }) => {
  const [form, setForm] = useState({ party_id: '', bill_date: todayIST(), gst_percent: 0, bill_no: '', remarks: '' });
  const [rows, setRows] = useState([]);
  const [chosen, setChosen] = useState(new Set());
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [made, setMade] = useState(null);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  useEffect(() => { if (open) { setMade(null); setChosen(new Set()); setForm(f => ({ ...f, bill_date: todayIST(), bill_no: '', remarks: '', gst_percent: 0 })); } }, [open]);
  useEffect(() => {
    if (!open || !form.party_id) { setRows([]); return; }
    setLoading(true);
    book.api.entries({ party_id: form.party_id, status: 'active', billed: false })
      .then(d => { setRows([...(d.entries || [])].reverse()); setChosen(new Set()); })
      .catch(e => toast.error(errText(e, 'List load nahi hui'))).finally(() => setLoading(false));
  }, [open, form.party_id, book]);
  const picked = useMemo(() => rows.filter(r => chosen.has(r.id)), [rows, chosen]);
  const sites = new Set(picked.map(r => r.site_id)).size;
  const net = picked.reduce((s, r) => s + (r.total_amount || 0), 0);
  const gst = Math.round(net * Number(form.gst_percent)) / 100;
  const late = picked.some(r => r.entry_date > form.bill_date);
  const toggle = id => setChosen(c => { const n = new Set(c); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const all = () => setChosen(c => (c.size === rows.length ? new Set() : new Set(rows.map(r => r.id))));
  const save = async () => {
    setSaving(true);
    const { bill_no: billNo, ...rest } = form;
    try { const d = await book.api.bill({ ...rest, [book.invoiceKey]: billNo, gst_percent: Number(form.gst_percent), entry_ids: picked.map(r => r.id) }); toast.success(d.message); setMade(d.bills); onDone(); }
    catch (e) { toast.error(errText(e, 'Bill nahi bana')); } finally { setSaving(false); }
  };
  return (
    <ReportModal open={open} onClose={onClose} title={book.billLabel} subtitle={`Ek ${book.who.toLowerCase()}: bina bill wali ${book.ones} chuniye (har site ka apna bill banta hai)`} size="xl" testId={`${book.bp}-modal`}>
      {made ? <Done book={book} bills={made} onClose={onClose} /> : (
        <div className="space-y-4 p-5">
          <div className="grid gap-3 sm:grid-cols-3">
            <Pick label={book.who}><select className={fieldClass} value={form.party_id} onChange={e => set({ party_id: e.target.value })} data-testid={`${book.bp}-party`}><option value="">{book.who} chuniye</option>{parties.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Pick>
            <Pick label="Bill ki tareekh"><Input type="date" entry className={fieldClass} max={todayIST()} value={form.bill_date} onChange={e => set({ bill_date: e.target.value })} data-testid={`${book.bp}-date`} /></Pick>
            <Pick label={`${book.who} ka bill no`}><input className={fieldClass} maxLength={60} value={form.bill_no} onChange={e => set({ bill_no: e.target.value })} data-testid={`${book.bp}-bill-no`} /></Pick>
          </div>
          {loading ? <Loader2 className="mx-auto h-6 w-6 animate-spin text-sky-600" />
            : !form.party_id ? <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-600" data-testid={`${book.bp}-hint`}>Pehle {book.who.toLowerCase()} chuniye.</p>
            : rows.length ? <TripPicker book={book} rows={rows} chosen={chosen} onToggle={toggle} onAll={all} />
            : <p className="rounded-xl bg-amber-50 p-4 text-sm text-amber-800" data-testid={`${book.bp}-empty`}>Is {book.who.toLowerCase()} ki koi bina bill wali {book.one} nahi hai.</p>}
          <div className="grid gap-3 sm:grid-cols-2">
            <Pick label="GST %"><select className={fieldClass} value={form.gst_percent} onChange={e => set({ gst_percent: e.target.value })} data-testid={`${book.bp}-gst`}>{GST.map(g => <option key={g} value={g}>{g}%</option>)}</select></Pick>
            <Pick label="Remarks (optional)"><input className={fieldClass} maxLength={500} value={form.remarks} onChange={e => set({ remarks: e.target.value })} data-testid={`${book.bp}-remarks`} /></Pick>
          </div>
          {sites > 1 && <p className="rounded-lg bg-sky-50 px-3 py-2 text-sm text-sky-800" data-testid={`${book.bp}-sites`}>Chuni {book.ones} {sites} sites ki hain: {sites} bill banenge (har site ka hissa usi site ka baaki), bill no ek hi.</p>}
          {late && <p className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700" data-testid={`${book.bp}-late`}>Kuch chuni {book.ones} bill ki tareekh ke baad ki hain; tareekh aage kariye.</p>}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
            <p className="text-sm text-slate-600" data-testid={`${book.bp}-total`}>Rakam {formatCurrency(net)}{gst > 0 && <> + GST {formatCurrency(gst)}</>} = <span className="text-lg font-black text-slate-900">{formatCurrency(net + gst)}</span></p>
            <Button onClick={save} disabled={saving || !picked.length || late} className="bg-emerald-700 text-white hover:bg-emerald-800" data-testid={`${book.bp}-save`}>
              {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Receipt className="mr-2 h-4 w-4" />}Bill banao ({picked.length})</Button>
          </div>
        </div>
      )}
    </ReportModal>
  );
};
