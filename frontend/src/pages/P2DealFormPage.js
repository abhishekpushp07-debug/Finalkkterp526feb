import React, { useState, useEffect } from 'react';
import { UnresolvedP2Source } from '../components/access/SourceFields';
import { useFinancialSave, financialError } from '../hooks/useFinancialSave';
import { useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import {
  ArrowLeft, FileText, Save, Loader2
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { SmartPartySelector } from '../components/SmartSelectors';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { todayIST } from '../utils/istDate';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const P2DealFormPage = () => {
  const navigate = useNavigate();
  const photos = useFormPhotos();
  const [saving, setSaving] = useState(false);
  const save = useFinancialSave();
  const [form, setForm] = useState({
    deal_date: todayIST(),
    counterparty_party_id: '',
    bill_amount: '',
    commission_type: 'PERCENT',
    commission_rate_or_amount: '3',
    notes: '',
  });

  useEffect(() => {}, []);

  const billAmt = parseFloat(form.bill_amount) || 0;
  const commRate = parseFloat(form.commission_rate_or_amount) || 0;
  const commission = form.commission_type === 'PERCENT' ? Math.round((billAmt * commRate / 100 + Number.EPSILON) * 100) / 100 : commRate;
  const netReceivable = Math.round((billAmt - commission) * 100) / 100;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.counterparty_party_id) { toast.error('Select a party'); return; }
    if (billAmt <= 0) { toast.error('Bill amount must be positive'); return; }
    if (saving) return;
    if (commission < 0 || commission > billAmt) { toast.error('Commission must be between zero and the gross amount'); return; }
    setSaving(true);
    try {
      const response = await save('/api/p2/deals', {
        ...form,
        bill_amount: billAmt,
        commission_rate_or_amount: commRate,
      });
      toast.success('P2 deal created');
      await photos.saveTo('p2_deals', response.data.deal.id);
      navigate(`/p2/${response.data.deal.id}`);
    } catch (err) { toast.error(financialError(err, 'Failed to create deal')); }
    finally { setSaving(false); }
  };

  return (
    <div className="min-h-screen w-full min-w-0 max-w-full" style={{ background: 'linear-gradient(160deg,#fff1f2 0%,#ffe4e6 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6" data-testid="p2-deal-form">
      <div className="flex items-center gap-3">
        <button onClick={() => navigate('/p2')} className="p-2 hover:bg-slate-100 rounded-lg" data-testid="back-btn"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
        <div className="p-2.5 rounded-xl bg-gradient-to-br from-rose-600 to-pink-700"><FileText className="w-5 h-5 text-white" /></div>
        <div>
          <h1 className="text-xl font-bold text-slate-900">New P2 Deal</h1>
          <p className="text-sm text-slate-500">Commercial deal · commission and collections</p>
        </div>
      </div>

      <UnresolvedP2Source />
      <form onSubmit={handleSubmit} className="space-y-6" data-testid="p2-create-form">
        <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-slate-500 block mb-1">Deal Date *</label>
              <Input type="date" value={form.deal_date} onChange={e => setForm(f => ({ ...f, deal_date: e.target.value }))} data-testid="deal-date" />
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-1">Counterparty *</label>
              <SmartPartySelector
                partyType="supplier"
                value={form.counterparty_party_id}
                onChange={v => setForm(f => ({ ...f, counterparty_party_id: v || '' }))}
                placeholder="Search supplier..."
                testId="party-select"
              />
            </div>
          </div>

          <div>
            <label className="text-xs text-slate-500 block mb-1">Gross Deal Amount *</label>
            <Input type="number" min="0.01" step="0.01" required value={form.bill_amount} onChange={e => setForm(f => ({ ...f, bill_amount: e.target.value }))} placeholder="e.g. 20000" className="text-lg" data-testid="bill-amount" />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-slate-500 block mb-1">Commission Type</label>
              <Select value={form.commission_type} onValueChange={v => setForm(f => ({ ...f, commission_type: v }))}>
                <SelectTrigger data-testid="commission-type"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="PERCENT">Percentage (%)</SelectItem>
                  <SelectItem value="FLAT">Flat Amount</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-1">{form.commission_type === 'PERCENT' ? 'Rate (%)' : 'Amount'}</label>
              <Input type="number" step="0.01" value={form.commission_rate_or_amount} onChange={e => setForm(f => ({ ...f, commission_rate_or_amount: e.target.value }))} data-testid="commission-rate" />
            </div>
          </div>

          <div><label className="text-xs text-slate-500 block mb-1">Notes</label><Input value={form.notes} onChange={e => setForm(f => ({ ...f, notes: e.target.value }))} placeholder="Optional notes..." data-testid="notes" /></div>
        </div>

        {/* Computed Summary */}
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-5 space-y-3">
          <h3 className="font-semibold text-rose-800 text-sm">Deal Summary</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-center">
            <div><p className="text-xs text-slate-500">Gross Amount</p><p data-testid="p2-preview-gross" className="text-lg font-bold text-slate-900 break-all">{formatCurrency(billAmt)}</p></div>
            <div><p className="text-xs text-rose-500">Commission ({form.commission_type === 'PERCENT' ? `${commRate}%` : 'Flat'})</p><p data-testid="p2-preview-commission" className="text-lg font-bold text-rose-700 break-all">{formatCurrency(commission)}</p></div>
            <div><p className="text-xs text-blue-500">Net Receivable</p><p data-testid="p2-preview-net" className="text-lg font-bold text-blue-700 break-all">{formatCurrency(netReceivable)}</p></div>
          </div>
          <p className="text-xs text-slate-500 text-center">Commission posts as Office Site expense. Net receivable tracked as P2 outstanding.</p>
        </div>

        <FormPhotos photos={photos} />

        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={() => navigate('/p2')}>Cancel</Button>
          <Button type="submit" disabled={saving} className="bg-rose-600 hover:bg-rose-700" data-testid="submit-btn">
            {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}Create Deal
          </Button>
        </div>
      </form>
      </div>
    </div>
  );
};

export default P2DealFormPage;
