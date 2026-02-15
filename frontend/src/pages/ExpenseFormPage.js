import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { expenseAPI, bankAPI } from '../services/api';
import { ArrowLeft, Save, Loader2, Banknote } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Switch } from '../components/ui/switch';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';

const CATEGORIES = [
  'Fuel & Transport', 'Site Consumables', 'Office Supplies', 'Repairs & Maintenance',
  'Food & Refreshments', 'Utilities', 'Travel', 'Miscellaneous', 'Labour Charges',
  'Equipment Hire', 'Safety Equipment', 'Water Supply', 'Communication', 'Legal & Professional'
];

const ExpenseFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [banks, setBanks] = useState([]);
  const [formData, setFormData] = useState({
    expense_date: new Date().toISOString().split('T')[0],
    site_id: '', category: '', description: '', party_id: null,
    bank_account_id: '', is_cash: true, amount: 0, remarks: ''
  });

  useEffect(() => {
    bankAPI.getBankAccounts().then(r => setBanks(r.data.bank_accounts || [])).catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.site_id) { toast.error('Please select a site'); return; }
    if (!formData.category) { toast.error('Please select a category'); return; }
    if (!formData.description) { toast.error('Please enter a description'); return; }
    if (formData.amount <= 0) { toast.error('Please enter a valid amount'); return; }

    setLoading(true);
    try {
      await expenseAPI.createExpense(formData);
      toast.success('Expense created successfully!');
      navigate('/expenses');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create expense');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-slide-in max-w-3xl">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/expenses')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">New Expense</h1>
          <p className="text-slate-500">Record a site or office expense</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Expense Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>Expense Date *</Label>
              <Input type="date" value={formData.expense_date} onChange={(e) => setFormData({ ...formData, expense_date: e.target.value })} className="input-glossy" required data-testid="expense-date" />
            </div>
            <div className="space-y-2">
              <Label>Site *</Label>
              <Select value={formData.site_id} onValueChange={(v) => setFormData({ ...formData, site_id: v })}>
                <SelectTrigger data-testid="expense-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Category *</Label>
              <Select value={formData.category} onValueChange={(v) => setFormData({ ...formData, category: v })}>
                <SelectTrigger data-testid="expense-category"><SelectValue placeholder="Select category" /></SelectTrigger>
                <SelectContent>{CATEGORIES.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Amount *</Label>
              <div className="relative">
                <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 font-medium">₹</span>
                <Input type="number" step="0.01" value={formData.amount} onChange={(e) => setFormData({ ...formData, amount: parseFloat(e.target.value) || 0 })} className="input-glossy pl-8 text-xl font-bold" required data-testid="expense-amount" />
              </div>
            </div>
            <div className="md:col-span-2 space-y-2">
              <Label>Description *</Label>
              <Input value={formData.description} onChange={(e) => setFormData({ ...formData, description: e.target.value })} placeholder="Describe the expense" required data-testid="expense-description" />
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Payment Mode</h2>
          <div className="flex items-center justify-between p-4 bg-slate-50 rounded-xl mb-4">
            <div className="flex items-center gap-3">
              <Banknote className={`w-5 h-5 ${formData.is_cash ? 'text-emerald-600' : 'text-slate-400'}`} />
              <div>
                <p className="font-medium text-slate-800">Cash Payment</p>
                <p className="text-sm text-slate-500">Mark if paid in cash</p>
              </div>
            </div>
            <Switch checked={formData.is_cash} onCheckedChange={(v) => setFormData({ ...formData, is_cash: v, bank_account_id: v ? '' : formData.bank_account_id })} data-testid="is-cash-switch" />
          </div>
          {!formData.is_cash && (
            <div className="space-y-2">
              <Label>Bank Account</Label>
              <Select value={formData.bank_account_id} onValueChange={(v) => setFormData({ ...formData, bank_account_id: v })}>
                <SelectTrigger data-testid="expense-bank"><SelectValue placeholder="Select bank" /></SelectTrigger>
                <SelectContent>{banks.map(b => <SelectItem key={b.id} value={b.id}>{b.bank_name} - {b.account_no.slice(-4)}</SelectItem>)}</SelectContent>
              </Select>
            </div>
          )}
        </div>

        <div className="glass-card p-6">
          <Label>Remarks</Label>
          <Textarea value={formData.remarks} onChange={(e) => setFormData({ ...formData, remarks: e.target.value })} placeholder="Any additional notes..." rows={3} className="mt-2" data-testid="expense-remarks" />
        </div>

        <div className="flex items-center justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/expenses')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-accent" disabled={loading} data-testid="submit-expense-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />Create Expense</>}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default ExpenseFormPage;
