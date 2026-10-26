import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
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
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const ReceiptFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [banks, setBanks] = useState([]);
  const [formData, setFormData] = useState({
    receipt_date: new Date().toISOString().split('T')[0],
    site_id: '', ra_bill_no: '', gross_amount: 0,
    tds_deduction: 0, gst_deduction: 0, retention_deduction: 0, other_deduction: 0,
    net_amount: 0, payment_mode: 'cheque', cheque_no: '', bank_account_id: '', remarks: '',
    tds_treatment: 'expense', gst_treatment: 'expense', other_treatment: 'expense', retention_basis: 'deferred'
  });

  useEffect(() => {
    bankAPI.getBankAccounts().then(r => setBanks(r.data.accounts || r.data.bank_accounts || [])).catch(() => toast.error('Bank accounts could not be loaded'));
  }, []);

  useEffect(() => {
    const gross = parseFloat(formData.gross_amount) || 0;
    const tds = parseFloat(formData.tds_deduction) || 0;
    const gst = parseFloat(formData.gst_deduction) || 0;
    const retention = parseFloat(formData.retention_deduction) || 0;
    const other = parseFloat(formData.other_deduction) || 0;
    setFormData(prev => ({ ...prev, net_amount: Math.round((gross - tds - gst - retention - other) * 100) / 100 }));
  }, [formData.gross_amount, formData.tds_deduction, formData.gst_deduction, formData.retention_deduction, formData.other_deduction]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.site_id) { toast.error('Please select a site'); return; }
    if (formData.gross_amount <= 0) { toast.error('Please enter gross amount'); return; }

    setLoading(true);
    try {
      const response = await receiptAPI.createReceipt(formData);
      toast.success('Receipt created successfully!');
      navigate(`/receipts/${response.data.receipt.id}`);
    } catch (error) {
      toast.error(typeof error.response?.data?.detail === 'string' ? error.response.data.detail : 'Check the amounts, receiving bank and bank reference.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-w-0 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#d1fae5 50%,#f8fafc 100%)' }} data-testid="receipt-form-page">
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/receipts')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">New Government Receipt</h1>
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
              <Select value={formData.site_id} onValueChange={(v) => setFormData({ ...formData, site_id: v })}>
                <SelectTrigger data-testid="receipt-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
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
                <Input type="number" step="0.01" value={formData.gross_amount} onChange={(e) => setFormData({ ...formData, gross_amount: parseFloat(e.target.value) || 0 })} className="input-glossy pl-8 text-lg font-bold" required data-testid="receipt-gross" />
              </div>
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Deductions</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>TDS Deduction</Label>
              <Input type="number" step="0.01" value={formData.tds_deduction} onChange={(e) => setFormData({ ...formData, tds_deduction: parseFloat(e.target.value) || 0 })} className="input-glossy" data-testid="receipt-tds" />
            </div>
            <div className="space-y-2">
              <Label>GST Deduction</Label>
              <Input type="number" step="0.01" value={formData.gst_deduction} onChange={(e) => setFormData({ ...formData, gst_deduction: parseFloat(e.target.value) || 0 })} className="input-glossy" data-testid="receipt-gst" />
            </div>
            <div className="space-y-2">
              <Label>Retention</Label>
              <Input type="number" step="0.01" value={formData.retention_deduction} onChange={(e) => setFormData({ ...formData, retention_deduction: parseFloat(e.target.value) || 0 })} className="input-glossy" data-testid="receipt-retention" />
            </div>
            <div className="space-y-2">
              <Label>Other Deduction</Label>
              <Input type="number" step="0.01" value={formData.other_deduction} onChange={(e) => setFormData({ ...formData, other_deduction: parseFloat(e.target.value) || 0 })} className="input-glossy" data-testid="receipt-other" />
            </div>
          </div>
          <div className="mt-6 p-4 bg-emerald-50 rounded-xl border border-emerald-200">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">{['tds', 'gst', 'other'].map(key => <label className="text-sm space-y-1" key={key}>{key.toUpperCase()} classification<select className="w-full min-w-0 rounded border bg-white p-2" data-testid={`receipt-${key}-treatment`} value={formData[`${key}_treatment`]} onChange={e => setFormData(p => ({ ...p, [`${key}_treatment`]: e.target.value }))}><option value="expense">Permanent deduction / expense</option><option value="recoverable">Recoverable deduction / tax credit</option></select></label>)}<label className="text-sm space-y-1">Retention revenue basis<select className="w-full min-w-0 rounded border bg-white p-2" data-testid="receipt-retention-basis" value={formData.retention_basis} onChange={e => setFormData(p => ({ ...p, retention_basis: e.target.value }))}><option value="deferred">Recognise when retention is collected</option><option value="earned">Already earned in this certified gross</option></select></label></div>
            <div className="flex justify-between items-center">
              <span className="text-lg font-semibold text-slate-700">Net Amount</span>
              <span className="text-2xl font-bold text-emerald-700" data-testid="receipt-net">₹{(formData.net_amount || 0).toLocaleString('en-IN')}</span>
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Payment Info</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>Payment Mode</Label>
              <Select value={formData.payment_mode} onValueChange={(v) => setFormData({ ...formData, payment_mode: v })}>
                <SelectTrigger data-testid="receipt-mode"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="cheque">Cheque</SelectItem>
                  <SelectItem value="neft">NEFT/RTGS</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Cheque/Ref No</Label>
              <Input value={formData.cheque_no} onChange={(e) => setFormData({ ...formData, cheque_no: e.target.value })} placeholder="Reference number" className="input-glossy" data-testid="receipt-cheque" />
            </div>
            <div className="space-y-2">
              <Label>Bank Account</Label>
              <Select value={formData.bank_account_id || "none"} onValueChange={(v) => setFormData({ ...formData, bank_account_id: v === "none" ? "" : v })}>
                <SelectTrigger data-testid="receipt-bank"><SelectValue placeholder="Select bank" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">-- None --</SelectItem>
                  {banks.map(b => <SelectItem data-testid={`receipt-bank-option-${b.id}`} key={b.id} value={b.id}>{b.bank_name} - {(b.account_no || b.account_number || '').slice(-4)}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <Label>Remarks</Label>
          <Textarea value={formData.remarks} onChange={(e) => setFormData({ ...formData, remarks: e.target.value })} placeholder="Any additional notes..." rows={3} className="mt-2" data-testid="receipt-remarks" />
        </div>

        <div className="flex items-center justify-end gap-4">
          <Button data-testid="receipt-create-cancel" type="button" variant="outline" onClick={() => navigate('/receipts')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-primary" disabled={loading} data-testid="submit-receipt-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />Create Receipt</>}
          </Button>
        </div>
      </form>
      </div>
    </div>
  );
};

export default ReceiptFormPage;
