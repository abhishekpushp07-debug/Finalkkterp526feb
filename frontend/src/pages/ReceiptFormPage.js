import React, { useState, useEffect } from 'react';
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

const AMOUNTS = ['gross_amount', 'tds_deduction', 'gst_deduction', 'retention_deduction', 'other_deduction', ...OTHER_PARTS.map(([k]) => k)];
const r2 = v => Math.round(v * 100) / 100;
// The Other box holds any other cut; Seigniorage / Time Extension / Labour Cess are saved by name and counted inside Other Deduction.
const withOther = f => ({ ...f, ...Object.fromEntries(AMOUNTS.map(k => [k, Number(f[k]) || 0])),
  other_deduction: r2((Number(f.other_deduction) || 0) + OTHER_PARTS.reduce((s, [k]) => s + (Number(f[k]) || 0), 0)) });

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
    net_amount: 0, payment_mode: 'cheque', cheque_no: '', bank_account_id: '', remarks: ''
  });

  useEffect(() => {
    if (!editId) return;
    receiptAPI.getReceipt(editId).then(({ data: { receipt: r } }) => {
      const parts = OTHER_PARTS.reduce((s, [k]) => s + (Number(r[k]) || 0), 0);
      setFormData({ receipt_date: r.receipt_date, site_id: r.site_id, ra_bill_no: r.ra_bill_no || '', gross_amount: r.gross_amount,
        tds_deduction: r.tds_deduction || '', gst_deduction: r.gst_deduction || '', retention_deduction: r.retention_deduction || '',
        other_deduction: r2((r.other_deduction || 0) - parts) || '', ...Object.fromEntries(OTHER_PARTS.map(([k]) => [k, r[k] || ''])),
        net_amount: r.net_amount, payment_mode: r.payment_mode || 'cheque', cheque_no: r.cheque_no || '', bank_account_id: r.bank_account_id || '',
        remarks: r.remarks || '', correction_reason: '', _checked: r.checked_status === 'checked' });
    }).catch(() => toast.error('Receipt could not be loaded'));
  }, [editId]);

  useEffect(() => {
    bankAPI.getBankAccounts().then(r => setBanks(r.data.accounts || r.data.bank_accounts || [])).catch(() => toast.error('Bank accounts could not be loaded'));
  }, []);

  useEffect(() => {
    const v = withOther(formData);
    setFormData(prev => ({ ...prev, net_amount: r2(v.gross_amount - v.tds_deduction - v.gst_deduction - v.retention_deduction - v.other_deduction) }));
  }, [formData.gross_amount, formData.tds_deduction, formData.gst_deduction, formData.retention_deduction, formData.other_deduction, formData.seigniorage_fee, formData.time_extension_charge, formData.labour_cess]); // eslint-disable-line react-hooks/exhaustive-deps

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
        await receiptAPI.updateReceipt(editId, withOther(edited));
        toast.success('Receipt updated · it goes back to Checking');
        navigate(`/receipts/${editId}`);
        return;
      }
      const response = await receiptAPI.createReceipt(withOther(formData));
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
              <Input type="date" value={formData.receipt_date} onChange={(e) => setFormData({ ...formData, receipt_date: e.target.value })} className="input-glossy" required data-testid="receipt-date" />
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
              <Label>Gross Amount *</Label>
              <div className="relative">
                <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500">₹</span>
                <Input type="number" step="0.01" value={formData.gross_amount} onChange={(e) => setFormData({ ...formData, gross_amount: e.target.value })} className="input-glossy text-lg font-bold" style={{ paddingLeft: '2rem' }} placeholder="0" required data-testid="receipt-gross" />
              </div>
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-1">Cut by government (cross)</h2><p className="text-xs text-slate-500 mb-4">TDS / GST / Seigniorage / Time Extension / Labour Cess / Other are kharcha on this date. Retention is held — income only when it comes back.</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>TDS Deduction</Label>
              <Input type="number" step="0.01" value={formData.tds_deduction} onChange={(e) => setFormData({ ...formData, tds_deduction: e.target.value })} className="input-glossy" data-testid="receipt-tds" />
            </div>
            <div className="space-y-2">
              <Label>GST Deduction</Label>
              <Input type="number" step="0.01" value={formData.gst_deduction} onChange={(e) => setFormData({ ...formData, gst_deduction: e.target.value })} className="input-glossy" data-testid="receipt-gst" />
            </div>
            <div className="space-y-2">
              <Label>Retention (held by govt)</Label>
              <Input type="number" step="0.01" value={formData.retention_deduction} onChange={(e) => setFormData({ ...formData, retention_deduction: e.target.value })} className="input-glossy" data-testid="receipt-retention" />
            </div>
            {OTHER_PARTS.map(([k, l]) => (
              <div className="space-y-2" key={k}>
                <Label>{l}</Label>
                <Input type="number" step="0.01" min="0" value={formData[k]} onChange={(e) => setFormData({ ...formData, [k]: e.target.value })} className="input-glossy" data-testid={`receipt-${k.replaceAll('_', '-')}`} />
              </div>
            ))}
            <div className="space-y-2">
              <Label>Any Other Deduction</Label>
              <Input type="number" step="0.01" value={formData.other_deduction} onChange={(e) => setFormData({ ...formData, other_deduction: e.target.value })} className="input-glossy" data-testid="receipt-other" />
            </div>
          </div>
          <p className="mt-3 text-xs text-slate-500" data-testid="receipt-other-note">Seigniorage Fee, Time Extension and Labour Cess are counted inside Other Deduction in every report.</p>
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
