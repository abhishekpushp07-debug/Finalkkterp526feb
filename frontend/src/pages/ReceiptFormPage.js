import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { receiptAPI, bankAPI } from '../services/api';
import { ArrowLeft, Save, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';
import { ReceiptBreakdown } from '../components/receipts/ReceiptBreakdown';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { OTHER_PARTS } from '../components/receipts/receiptMath';
import { todayIST } from '../utils/istDate';
import { RaBillGst, RATES } from '../components/receipts/RaBillGst';
import { RaGstMode, RaGstAdded, addedValues } from '../components/receipts/RaGstEntry';
import { GstCutHint } from '../components/receipts/GstCutHint';
import { TimeExtensionChoice } from '../components/receipts/TimeExtensionChoice';

const AMOUNTS = ['gross_amount', 'tds_deduction', 'gst_deduction', 'retention_deduction', 'other_deduction', ...OTHER_PARTS.map(([k]) => k)];
const r2 = v => Math.round(v * 100) / 100;
// The % that the gross and RA GST on the form already stand for (first the given ones, then 18 / 12 / 5); null = a typed amount.
const fitRate = (g, t, ...given) => [...given, ...RATES].find(r => r > 0 && Number(g) > 0 && t !== '' && t !== null && t !== undefined && r2((Number(g) * r) / (100 + r)) === Number(t)) ?? null;
// The Other box holds any other cut; the named non-refundable parts are saved by name and counted inside Other Deduction.
const withOther = f => ({ ...f, ...Object.fromEntries(AMOUNTS.map(k => [k, Number(f[k]) || 0])),
  other_deduction: r2((Number(f.other_deduction) || 0) + OTHER_PARTS.reduce((s, [k]) => s + (Number(f[k]) || 0), 0)), expected_amount: f.expected_amount ? Number(f.expected_amount) : null,
  ra_bill_gst: f.ra_bill_gst === '' || f.ra_bill_gst === null || f.ra_bill_gst === undefined ? null : Number(f.ra_bill_gst) });
// Owner note 8 Dec: every govt cut shown under its own heading. Same saved fields; only the grouping and names are new.
const CUT_GROUPS = [
  ['Tax Credit', 'Income Tax (TDS) and GST cut by the department: kharcha on this date as today, and your tax credit.', [['tds_deduction', 'Income Tax (TDS)', 'receipt-tds'], ['gst_deduction', 'GST (TDS on GST)', 'receipt-gst']]],
  ['Refundable', 'Comes back later: income only on the day it comes.', [['retention_deduction', 'Security Deposit / Retention', 'receipt-retention'], ['retention_due_date', 'Retention return date (blank = site date)', 'receipt-retention-date', 'date']]],
  ['Non-refundable', 'Never comes back: kharcha on this date.', [...OTHER_PARTS.map(([k, l]) => [k, l, `receipt-${k.replaceAll('_', '-')}`]), ['other_deduction', 'Any Other Deduction', 'receipt-other']]],
];

const ReceiptFormPage = () => {
  const navigate = useNavigate();
  const { id: editId } = useParams();   // /receipts/:id/edit corrects an original receipt
  const photos = useFormPhotos();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [banks, setBanks] = useState(null);
  const [formData, setFormData] = useState({
    receipt_date: todayIST(),
    site_id: '', ra_bill_no: '', gross_amount: '',
    tds_deduction: '', gst_deduction: '', retention_deduction: '', other_deduction: '', seigniorage_fee: '', time_extension_charge: '', labour_cess: '',
    time_extension_basis: 'penalty', time_extension_due_date: '',
    net_amount: 0, payment_mode: 'cheque', cheque_no: '', bank_account_id: '', remarks: '', retention_due_date: '', expected_amount: '', ra_bill_gst: '', retention_kind: ''
  });

  useEffect(() => {
    if (!editId) return;
    receiptAPI.getReceipt(editId).then(({ data: { receipt: r } }) => {
      const parts = OTHER_PARTS.reduce((s, [k]) => s + (Number(r[k]) || 0), 0);
      setFormData({ receipt_date: r.receipt_date, site_id: r.site_id, ra_bill_no: r.ra_bill_no || '', gross_amount: r.gross_amount,
        tds_deduction: r.tds_deduction || '', gst_deduction: r.gst_deduction || '', retention_deduction: r.retention_deduction || '',
        other_deduction: r2((r.other_deduction || 0) - parts) || '', ...Object.fromEntries(OTHER_PARTS.map(([k]) => [k, r[k] || ''])),
        time_extension_basis: r.time_extension_basis || 'penalty', time_extension_due_date: r.time_extension_due_date || '',
        net_amount: r.net_amount, payment_mode: r.payment_mode || 'cheque', cheque_no: r.cheque_no || '', bank_account_id: r.bank_account_id || '',
        remarks: r.remarks || '', retention_due_date: r.retention_due_date || '', expected_amount: r.expected_amount ?? '', ra_bill_gst: r.ra_bill_gst ?? '', correction_reason: '', _checked: r.checked_status === 'checked',
        retention_kind: r.retention_kind || '' });
      const mode = r.ra_gst_mode || 'inside';   // R-BUG-131: reopens the way it was entered, with its own (even custom) %
      setGstMode(mode);
      if (mode === 'added') setAdded({ base: r.gross_amount ? String(r2(r.gross_amount - (r.ra_bill_gst || 0))) : '', rate: r.ra_gst_rate ?? null });
      else setInsideRate(fitRate(r.gross_amount, r.ra_bill_gst, r.ra_gst_rate));   // a saved 12% / 7.5% receipt keeps re-working its GST when the gross is corrected
    }).catch(() => toast.error('Receipt could not be loaded'));
  }, [editId]);

  // G1: GST andar / alag se jodo. A new receipt starts on the site's last choice; an edit always opens on the saved final gross.
  const [gstMode, setGstMode] = useState('inside');
  const [added, setAdded] = useState({ base: '', rate: null });
  const [insideRate, setInsideRate] = useState(null);   // the % pill picked in 'andar' mode: a new gross re-works the GST from it
  const touched = useRef(false);   // R-BUG-211: the person's own GST choice after a site change wins over a late site lookup
  const onInside = (value, rate = null) => {
    setInsideRate(rate);
    setFormData(f => ({ ...f, ra_bill_gst: value }));
  };
  const onGross = value => setFormData(f => ({ ...f, gross_amount: value,
    ...(insideRate ? { ra_bill_gst: Number(value) > 0 ? String(r2((Number(value) * insideRate) / (100 + insideRate))) : '' } : {}) }));
  const onAdded = v => {
    setAdded({ base: v.base, rate: v.rate });
    setFormData(f => ({ ...f, gross_amount: v.gross, ra_bill_gst: v.gst }));
  };
  const pickMode = (mode, rate = added.rate, keepBase = false) => {
    setGstMode(mode);
    if (mode === 'inside') setInsideRate(fitRate(formData.gross_amount, formData.ra_bill_gst, rate, added.rate));   // never an old site's / old mode's %
    let next = rate;
    if (mode === 'added' && keepBase && added.base) {
      const v = addedValues(added.base, rate);   // site changed while adding: same base, that site's %
      setFormData(f => ({ ...f, gross_amount: v.gross, ra_bill_gst: v.gst }));
    } else if (mode === 'added') {
      const g = Number(formData.gross_amount) || 0, t = Number(formData.ra_bill_gst) || 0;
      if (g && t && g > t) next = r2((t * 100) / (g - t));
      setAdded(a => ({ ...a, base: g ? String(r2(g - t)) : '' }));   // taken from the gross already there: no recalculation until base or % is changed
    }
    setAdded(a => ({ ...a, rate: next }));
  };
  // R-BUG-131/203: a site's GST way + % come only from that site's last SAVED receipt (never an unsaved choice on this device);
  // the form's own gross stays the money that came in, re-worked at that site's %.
  const latest = useRef({});
  latest.current = { formData, gstMode, added, insideRate };   // R-BUG-221: a late site answer works on what is on screen now
  const applySiteGst = memo => {
    const { formData, gstMode, added, insideRate } = latest.current;
    const g = Number(formData.gross_amount) || 0, t = Number(formData.ra_bill_gst) || 0;
    if (!memo?.rate) {   // a site with no saved % starts clean, never on the previous site's %
      setInsideRate(null);
      setAdded(a => ({ ...a, rate: null }));
      if (gstMode === 'added' && added.base) setFormData(f => ({ ...f, gross_amount: added.base, ra_bill_gst: '' }));
      else setFormData(f => (f.ra_bill_gst ? { ...f, ra_bill_gst: '' } : f));   // R-BUG-131: a typed GST amount of the previous site never stays either
      return;
    }
    if (memo.mode === 'added') {
      const base = gstMode === 'added' ? Number(added.base) || 0 : (g > t ? r2(g - t) : 0);
      setGstMode('added');
      setInsideRate(null);
      setAdded({ base: base ? String(base) : '', rate: memo.rate });
      if (base) { const v = addedValues(String(base), memo.rate); setFormData(f => ({ ...f, gross_amount: v.gross, ra_bill_gst: v.gst })); }
      return;
    }
    setGstMode('inside');
    setAdded({ base: '', rate: null });
    setInsideRate(memo.rate);
    setFormData(f => (Number(f.gross_amount) > 0 ? { ...f, ra_bill_gst: String(r2((Number(f.gross_amount) * memo.rate) / (100 + memo.rate))) } : f));
  };
  useEffect(() => {
    if (editId || !formData.site_id) return undefined;
    let live = true;
    touched.current = false;
    applySiteGst(null);   // R-BUG-131: the previous site's GST never stays while this site's is asked
    const none = () => toast.info('Is site ki pichhli GST nahi mili, khud chuniye');
    receiptAPI.lastGst(formData.site_id).then(({ data }) => {   // R-BUG-225: the last SAVED receipt of this site
      if (!live || touched.current) return;
      if (data?.rate) applySiteGst({ mode: data.mode || 'inside', rate: data.rate });
      else none();
    }).catch(() => { if (live && !touched.current) toast.error('Is site ki GST load nahi hui: GST khud chuniye'); });
    return () => { live = false; };
  }, [formData.site_id, editId]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    bankAPI.getBankAccounts().then(r => setBanks(r.data.accounts || r.data.bank_accounts || [])).catch(() => toast.error('Bank accounts could not be loaded'));
  }, []);

  useEffect(() => {
    const v = withOther(formData);
    setFormData(prev => ({ ...prev, net_amount: r2(v.gross_amount - v.tds_deduction - v.gst_deduction - v.retention_deduction - v.other_deduction) }));
  }, [formData.gross_amount, formData.tds_deduction, formData.gst_deduction, formData.retention_deduction, formData.other_deduction, formData.seigniorage_fee, formData.time_extension_charge, formData.labour_cess]); // eslint-disable-line react-hooks/exhaustive-deps

  // R-BUG-150: the held money marked Security Deposit goes to its own Tally ledger (blank = retention)
  const gstEntry = { ra_gst_mode: gstMode, ra_gst_rate: (gstMode === 'added' ? added.rate : insideRate) || null,
    retention_kind: Number(formData.retention_deduction) > 0 && formData.retention_kind === 'security' ? 'security' : null };
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.site_id) { toast.error('Please select a site'); return; }
    if (!(Number(formData.gross_amount) > 0)) { toast.error('Please enter gross amount'); return; }
    if (formData.net_amount < 0) { toast.error('Cuts are more than the gross amount'); return; }
    if (needsBank && !formData.bank_account_id) { toast.error('Select the bank account in which this money came'); return; }
    if (needsBank && !formData.cheque_no.trim()) { toast.error('Enter the cheque / transfer reference no.'); return; }

    setLoading(true);
    try {
      if (editId) {
        const { _checked, ...edited } = formData;
        const res = await receiptAPI.updateReceipt(editId, withOther({ ...edited, ...gstEntry }));
        toast.success(res.data?.message?.startsWith('RA bill') ? 'RA bill ka GST save hua · Checking wahi' : 'Receipt updated · it goes back to Checking');
        navigate(`/receipts/${editId}`);
        return;
      }
      const response = await receiptAPI.createReceipt(withOther({ ...formData, ...gstEntry }));
      toast.success('Receipt created successfully!');
      await photos.saveTo('govt_receipts', response.data.receipt.id);
      navigate(`/receipts/${response.data.receipt.id}`);
    } catch (error) {
      const detail = error.response?.data?.detail;
      toast.error(typeof detail === 'string' ? detail : (Array.isArray(detail) && detail[0]?.msg ? String(detail[0].msg).replace(/^Value error, /, '') : 'Check the amounts, receiving bank and bank reference.'));
    } finally {
      setLoading(false);
    }
  };

  const needsBank = formData.net_amount > 0;   // money that reached the bank needs the bank and its reference
  const noBank = Array.isArray(banks) && !banks.some(b => (b.status || 'active') === 'active');

  return (
    <div className="min-w-0 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#d1fae5 50%,#f8fafc 100%)' }} data-testid="receipt-form-page">
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/receipts')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">{editId ? 'Edit Government Receipt' : 'New Government Receipt'}</h1>
          <p className="text-slate-500">Record a government payment receipt</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Receipt Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>Receipt Date *</Label>
              <Input type="date" entry value={formData.receipt_date} onChange={(e) => setFormData({ ...formData, receipt_date: e.target.value })} className="input-glossy" required data-testid="receipt-date" />
            </div>
            <div className="space-y-2">
              <Label>Site *</Label>
              <Select value={formData.site_id} onValueChange={(v) => v && setFormData({ ...formData, site_id: v })}>
                <SelectTrigger data-testid="receipt-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>RA Bill No</Label>
              <Input value={formData.ra_bill_no} onChange={(e) => setFormData({ ...formData, ra_bill_no: e.target.value })} placeholder="e.g., RA-001" className="input-glossy" data-testid="receipt-ra-bill" />
            </div>
            <div className="space-y-2">
              <Label>{gstMode === 'added' ? 'Final Gross (bina GST + GST) *' : 'Gross Amount *'}</Label>
              <div className="relative">
                <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500">₹</span>
                <Input type="number" step="0.01" value={formData.gross_amount} onChange={(e) => onGross(e.target.value)} className="input-glossy text-lg font-bold" style={{ paddingLeft: '2rem' }} placeholder="0" required readOnly={gstMode === 'added'} data-testid="receipt-gross" />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Expected gross (full RA bill)</Label>
              <Input type="number" step="0.01" min="0" value={formData.expected_amount} onChange={(e) => setFormData({ ...formData, expected_amount: e.target.value })} className="input-glossy" placeholder="Blank = same as gross" data-testid="receipt-expected" />
              <p className="text-xs text-slate-500">Fill only when Govt certified less than the full bill. The rest shows as Govt pending until it comes.</p>
            </div>
            <div className="space-y-3">
              <RaGstMode mode={gstMode} onMode={m => { touched.current = true; pickMode(m); }} />
              {gstMode === 'added'
                ? <RaGstAdded key={formData.site_id} base={added.base} rate={added.rate} gross={formData.gross_amount} gst={formData.ra_bill_gst} onChange={v => { touched.current = true; onAdded(v); }} />
                : <RaBillGst gross={formData.gross_amount} value={formData.ra_bill_gst} rate={insideRate} onChange={(v, r) => { touched.current = true; onInside(v, r); }} />}
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-1">Cut by government (cross)</h2><p className="text-xs text-slate-500 mb-4">Tax Credit and Non-refundable cuts are kharcha on this date. Refundable (Security Deposit / Retention) is held — income only when it comes back.</p>
          {CUT_GROUPS.map(([title, note, fields]) => <section key={title} className="mb-5" data-testid={`receipt-group-${title.toLowerCase().replace(/\W+/g, '-')}`}>
            <h3 className="text-sm font-bold text-slate-700">{title}</h3><p className="text-[11px] text-slate-500 mb-2">{note}</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">{fields.map(([k, l, tid, type]) => (
              <div className="space-y-2" key={k}>
                <Label>{l}</Label>
                <Input type={type || 'number'} {...(type ? {} : { step: '0.01', min: '0' })} value={formData[k]} onChange={(e) => setFormData({ ...formData, [k]: e.target.value })} className="input-glossy" data-testid={tid} />
                {k === 'gst_deduction' && <GstCutHint cut={formData.gst_deduction} gross={formData.gross_amount} raGst={formData.ra_bill_gst} />}
                {k === 'retention_deduction' && Number(formData.retention_deduction) > 0 && (
                  <label className="flex items-center gap-2 text-xs text-slate-600" data-testid="receipt-retention-kind">
                    <input type="checkbox" checked={formData.retention_kind === 'security'} data-testid="receipt-retention-kind-security"
                      onChange={e => setFormData(f => ({ ...f, retention_kind: e.target.checked ? 'security' : '' }))} />
                    Yeh Security Deposit hai (CA ki Tally me alag ledger: Security Deposit with Department)
                  </label>
                )}
              </div>
            ))}</div>
          </section>)}
          <TimeExtensionChoice form={formData} set={patch => setFormData(f => ({ ...f, ...patch }))} />
          <p className="mt-3 text-xs text-slate-500" data-testid="receipt-other-note">Royalty / Seigniorage, Penalty / Time Extension and Labour Cess are counted inside Other Deduction (non-refundable) in every report.</p>
          {formData.net_amount < 0 && <p role="alert" className="mt-4 text-sm text-red-700" data-testid="receipt-net-negative">Cuts are more than the gross amount — please check the figures.</p>}
          <p className="sr-only" data-testid="receipt-net">{formData.net_amount}</p>
        </div>

        <ReceiptBreakdown source={withOther(formData)} />

        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Payment Info</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>Payment Mode</Label>
              <Select value={formData.payment_mode} onValueChange={(v) => v && setFormData({ ...formData, payment_mode: v })}>
                <SelectTrigger data-testid="receipt-mode"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="cheque">Cheque</SelectItem>
                  <SelectItem value="neft">NEFT/RTGS</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Cheque/Ref No{needsBank ? ' *' : ''}</Label>
              <Input value={formData.cheque_no} onChange={(e) => setFormData({ ...formData, cheque_no: e.target.value })} placeholder="Reference number" className="input-glossy" data-testid="receipt-cheque" />
            </div>
            <div className="space-y-2">
              <Label>Bank Account{needsBank ? ' *' : ''}</Label>
              <Select value={formData.bank_account_id || "none"} onValueChange={(v) => setFormData({ ...formData, bank_account_id: v === "none" ? "" : v })}>
                <SelectTrigger data-testid="receipt-bank"><SelectValue placeholder="Select bank" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">-- None --</SelectItem>
                  {(banks || []).filter(b => (b.status || 'active') === 'active').map(b => <SelectItem data-testid={`receipt-bank-option-${b.id}`} key={b.id} value={b.id}>{b.bank_name} - {(b.account_no || b.account_number || '').slice(-4)}</SelectItem>)}
                </SelectContent>
              </Select>
              {noBank && (
                <p className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-900" data-testid="receipt-no-bank-note">
                  Company ka koi bank account abhi master me nahi hai, isliye receipt save nahi hogi. Pehle Settings → Banks me company ka bank account jodiye.{' '}
                  <button type="button" onClick={() => navigate('/settings/banks')} className="font-bold underline" data-testid="receipt-open-banks">Banks kholiye</button>
                </p>
              )}
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <Label>Remarks</Label>
          <Textarea value={formData.remarks} onChange={(e) => setFormData({ ...formData, remarks: e.target.value })} placeholder="Any additional notes..." rows={3} className="mt-2" data-testid="receipt-remarks" />
        </div>

        {editId ? <div className="glass-card p-6">
          <Label>Correction reason {formData._checked && <span className="text-red-600">*</span>}</Label>
          <Textarea value={formData.correction_reason || ''} onChange={(e) => setFormData({ ...formData, correction_reason: e.target.value })} placeholder="Kya badla aur kyon (checked receipt ke liye zaroori)" rows={2} className="mt-2" data-testid="receipt-correction-reason" />
        </div> : <FormPhotos photos={photos} siteId={formData.site_id} />}

        <div className="flex items-center justify-end gap-4">
          <Button data-testid="receipt-create-cancel" type="button" variant="outline" onClick={() => navigate('/receipts')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-primary" disabled={loading} data-testid="submit-receipt-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />{editId ? 'Save Changes' : 'Create Receipt'}</>}
          </Button>
        </div>
      </form>
      </div>
    </div>
  );
};

export default ReceiptFormPage;
