import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { billAPI, partyAPI } from '../services/api';
import { ArrowLeft, Plus, Trash2, Save, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';

const BillFormPage = () => {
  const { id } = useParams();
  const isEdit = !!id;
  const navigate = useNavigate();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [loadingData, setLoadingData] = useState(isEdit);
  const [parties, setParties] = useState([]);
  const [formData, setFormData] = useState({
    bill_date: new Date().toISOString().split('T')[0], bill_type: 'supplier_bill',
    site_id: '', party_id: '', party_type: 'supplier', due_date: '', remarks: '',
    line_items: [{ item_name: '', description: '', unit: 'nos', quantity: 1, rate: 0, amount: 0, tax_percent: 0, tax_amount: 0, total_amount: 0 }]
  });

  useEffect(() => {
    loadParties('supplier');
    if (isEdit) loadBill();
  }, []);

  const loadBill = async () => {
    try {
      const res = await billAPI.getBill(id);
      const b = res.data.bill;
      const partyType = b.party_type || 'supplier';
      await loadParties(partyType);
      setFormData({
        bill_date: b.bill_date || '', bill_type: b.bill_type || 'supplier_bill',
        site_id: b.site_id || '', party_id: b.party_id || '', party_type: partyType,
        due_date: b.due_date || '', remarks: b.remarks || '',
        line_items: (b.line_items || []).map(l => ({
          item_name: l.item_name || '', description: l.description || '', unit: l.unit || 'nos',
          quantity: l.quantity || 0, rate: l.rate || 0, amount: l.amount || 0,
          tax_percent: l.tax_percent || 0, tax_amount: l.tax_amount || 0, total_amount: l.total_amount || l.amount || 0
        }))
      });
    } catch { toast.error('Failed to load bill'); navigate('/bills'); }
    finally { setLoadingData(false); }
  };

  const loadParties = async (type) => {
    try { const r = await partyAPI.getParties(type); setParties(r.data.parties || []); } catch {}
  };

  const handleBillTypeChange = (type) => {
    const map = { supplier_bill: 'supplier', subcontractor_bill: 'subcontractor', labour_bill: 'labour_contractor', staff_claim: 'staff', office_expense: 'supplier' };
    const pt = map[type] || 'supplier';
    setFormData({ ...formData, bill_type: type, party_type: pt, party_id: '' });
    loadParties(pt);
  };

  const handleLineChange = (index, field, value) => {
    const lines = [...formData.line_items];
    lines[index][field] = value;
    if (['quantity', 'rate', 'tax_percent'].includes(field)) {
      const qty = parseFloat(lines[index].quantity) || 0;
      const rate = parseFloat(lines[index].rate) || 0;
      const taxPct = parseFloat(lines[index].tax_percent) || 0;
      const amt = qty * rate;
      lines[index].amount = amt;
      lines[index].tax_amount = (amt * taxPct) / 100;
      lines[index].total_amount = amt + lines[index].tax_amount;
    }
    setFormData({ ...formData, line_items: lines });
  };

  const addLine = () => setFormData({ ...formData, line_items: [...formData.line_items, { item_name: '', description: '', unit: 'nos', quantity: 1, rate: 0, amount: 0, tax_percent: 0, tax_amount: 0, total_amount: 0 }] });
  const removeLine = (i) => { if (formData.line_items.length > 1) setFormData({ ...formData, line_items: formData.line_items.filter((_, idx) => idx !== i) }); };

  const totals = {
    subtotal: formData.line_items.reduce((s, l) => s + (parseFloat(l.amount) || 0), 0),
    tax: formData.line_items.reduce((s, l) => s + (parseFloat(l.tax_amount) || 0), 0),
    get total() { return this.subtotal + this.tax; }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.site_id) { toast.error('Select a site'); return; }
    if (!formData.party_id) { toast.error('Select a party'); return; }
    setLoading(true);
    try {
      const payload = { ...formData, subtotal: totals.subtotal, tax_amount: totals.tax, total_amount: totals.total };
      if (isEdit) { await billAPI.updateBill(id, payload); toast.success('Bill updated!'); }
      else { await billAPI.createBill(payload); toast.success('Bill created!'); }
      navigate('/bills');
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save bill'); }
    finally { setLoading(false); }
  };

  if (loadingData) return <div className="flex justify-center py-20"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>;

  return (
    <div className="space-y-6 animate-slide-in max-w-4xl">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/bills')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-2xl font-bold text-slate-800">{isEdit ? 'Edit Bill' : 'New Bill'}</h1><p className="text-slate-500">{isEdit ? 'Update bill details' : 'Create a new bill entry'}</p></div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Bill Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2"><Label>Bill Type *</Label>
              <Select value={formData.bill_type} onValueChange={handleBillTypeChange}><SelectTrigger data-testid="bill-type"><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="supplier_bill">Supplier Bill</SelectItem><SelectItem value="subcontractor_bill">Subcontractor Bill</SelectItem><SelectItem value="labour_bill">Labour Bill</SelectItem><SelectItem value="staff_claim">Staff Claim</SelectItem><SelectItem value="office_expense">Office Expense</SelectItem></SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Bill Date *</Label><Input type="date" value={formData.bill_date} onChange={(e) => setFormData({ ...formData, bill_date: e.target.value })} className="input-glossy" required data-testid="bill-date" /></div>
            <div className="space-y-2"><Label>Site *</Label>
              <Select value={formData.site_id} onValueChange={(v) => setFormData({ ...formData, site_id: v })}><SelectTrigger data-testid="bill-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Party *</Label>
              <Select value={formData.party_id} onValueChange={(v) => setFormData({ ...formData, party_id: v })}><SelectTrigger data-testid="bill-party"><SelectValue placeholder="Select party" /></SelectTrigger>
                <SelectContent>{parties.map(p => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}</SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Due Date</Label><Input type="date" value={formData.due_date} onChange={(e) => setFormData({ ...formData, due_date: e.target.value })} className="input-glossy" data-testid="bill-due-date" /></div>
          </div>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4"><h2 className="text-lg font-semibold text-slate-800">Line Items</h2><Button type="button" variant="outline" size="sm" onClick={addLine} data-testid="add-line-btn"><Plus className="w-4 h-4 mr-2" />Add Item</Button></div>
          <div className="space-y-4">
            {formData.line_items.map((line, i) => (
              <div key={i} className="p-4 bg-slate-50 rounded-xl space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-6 gap-4">
                  <div className="md:col-span-2 space-y-2"><Label>Item *</Label><Input value={line.item_name} onChange={(e) => handleLineChange(i, 'item_name', e.target.value)} placeholder="Item name" required data-testid={`line-item-${i}`} /></div>
                  <div className="space-y-2"><Label>Unit</Label><Input value={line.unit} onChange={(e) => handleLineChange(i, 'unit', e.target.value)} /></div>
                  <div className="space-y-2"><Label>Qty</Label><Input type="number" step="0.01" value={line.quantity} onChange={(e) => handleLineChange(i, 'quantity', e.target.value)} data-testid={`line-qty-${i}`} /></div>
                  <div className="space-y-2"><Label>Rate</Label><Input type="number" step="0.01" value={line.rate} onChange={(e) => handleLineChange(i, 'rate', e.target.value)} data-testid={`line-rate-${i}`} /></div>
                  <div className="space-y-2"><Label>Tax %</Label><Input type="number" step="0.01" value={line.tax_percent} onChange={(e) => handleLineChange(i, 'tax_percent', e.target.value)} /></div>
                </div>
                <div className="flex items-center justify-between pt-2">
                  <span className="text-sm text-slate-500">Amt: ₹{(line.amount || 0).toLocaleString('en-IN')} + Tax: ₹{(line.tax_amount || 0).toLocaleString('en-IN')}</span>
                  <div className="flex items-center gap-4">
                    <span className="text-lg font-semibold text-slate-800">₹{(line.total_amount || 0).toLocaleString('en-IN')}</span>
                    {formData.line_items.length > 1 && <Button type="button" variant="ghost" size="sm" onClick={() => removeLine(i)} className="text-red-500"><Trash2 className="w-4 h-4" /></Button>}
                  </div>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-6 pt-4 border-t border-slate-200 flex justify-end">
            <div className="w-64 space-y-2">
              <div className="flex justify-between text-sm"><span className="text-slate-500">Subtotal</span><span className="font-medium">₹{totals.subtotal.toLocaleString('en-IN')}</span></div>
              <div className="flex justify-between text-sm"><span className="text-slate-500">Tax</span><span className="font-medium">₹{totals.tax.toLocaleString('en-IN')}</span></div>
              <div className="flex justify-between text-lg font-bold pt-2 border-t"><span>Total</span><span className="text-pink-600">₹{totals.total.toLocaleString('en-IN')}</span></div>
            </div>
          </div>
        </div>

        <div className="glass-card p-6"><Label>Remarks</Label><Textarea value={formData.remarks} onChange={(e) => setFormData({ ...formData, remarks: e.target.value })} placeholder="Any additional notes..." rows={3} className="mt-2" data-testid="bill-remarks" /></div>

        <div className="flex items-center justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/bills')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-secondary" disabled={loading} data-testid="submit-bill-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />{isEdit ? 'Update Bill' : 'Create Bill'}</>}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default BillFormPage;
