import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { bankAPI, formatCurrency } from '../services/api';
import { 
  Plus, Edit, Landmark, Save, Loader2
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '../components/ui/dialog';
import { toast } from 'sonner';

const BanksPage = () => {
  const { hasPermission } = useAuth();
  const [banks, setBanks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editBank, setEditBank] = useState(null);
  const [form, setForm] = useState({ bank_name: '', account_name: '', account_no: '', ifsc_code: '', branch: '', opening_balance: 0 });

  useEffect(() => { loadBanks(); }, []);

  const loadBanks = async () => {
    setLoading(true);
    try { const res = await bankAPI.getBankAccounts(); setBanks(res.data.accounts || res.data.bank_accounts || []); }
    catch { toast.error('Failed to load bank accounts'); }
    finally { setLoading(false); }
  };

  const openCreate = () => {
    setEditBank(null);
    setForm({ bank_name: '', account_name: '', account_no: '', ifsc_code: '', branch: '', opening_balance: 0 });
    setDialogOpen(true);
  };

  const openEdit = (bank) => {
    setEditBank(bank);
    setForm({ bank_name: bank.bank_name, account_name: bank.account_name, account_no: bank.account_no, ifsc_code: bank.ifsc_code, branch: bank.branch || '', opening_balance: bank.opening_balance || 0 });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.bank_name || !form.account_no || !form.ifsc_code) { toast.error('Bank name, account no, and IFSC are required'); return; }
    setSaving(true);
    try {
      if (editBank) { await bankAPI.updateBankAccount(editBank.id, form); toast.success('Bank account updated'); }
      else { await bankAPI.createBankAccount(form); toast.success('Bank account created'); }
      setDialogOpen(false);
      loadBanks();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#eff6ff 0%,#dbeafe 50%,#f8fafc 100%)' }} data-testid="banks-page">
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="banks-title">Bank Accounts</h1>
          <p className="text-slate-500 mt-1">Manage company bank accounts</p>
        </div>
        {hasPermission('master_bank') && (
          <Button onClick={openCreate} className="btn-glossy-primary" data-testid="new-bank-btn">
            <Plus className="w-5 h-5 mr-2" />New Bank Account
          </Button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {loading ? (
          <div className="col-span-3 flex items-center justify-center h-48"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>
        ) : banks.length === 0 ? (
          <div className="col-span-3 glass-card p-16 text-center"><Landmark className="w-16 h-16 mx-auto text-slate-300 mb-4" /><p className="text-slate-500">No bank accounts found</p></div>
        ) : (
          banks.map(bank => (
            <div key={bank.id} className="glass-card p-6 hover:shadow-xl transition-all" data-testid={`bank-card-${bank.id}`}>
              <div className="flex items-start justify-between mb-4">
                <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-purple-400 to-purple-600 flex items-center justify-center">
                  <Landmark className="w-6 h-6 text-white" />
                </div>
                {hasPermission('master_bank') && (
                  <Button size="sm" variant="ghost" onClick={() => openEdit(bank)} data-testid={`edit-bank-${bank.id}`}><Edit className="w-4 h-4" /></Button>
                )}
              </div>
              <h3 className="text-lg font-bold text-slate-800">{bank.bank_name}</h3>
              <p className="text-sm text-slate-500 mt-1">{bank.account_name}</p>
              <div className="mt-4 space-y-2">
                <div className="flex justify-between text-sm"><span className="text-slate-500">A/C No</span><span className="font-medium text-slate-700">...{bank.account_no.slice(-4)}</span></div>
                <div className="flex justify-between text-sm"><span className="text-slate-500">IFSC</span><span className="font-medium text-slate-700">{bank.ifsc_code}</span></div>
                {bank.branch && <div className="flex justify-between text-sm"><span className="text-slate-500">Branch</span><span className="text-slate-700">{bank.branch}</span></div>}
              </div>
              <div className="mt-4 pt-4 border-t border-slate-100">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-slate-500">Opening Balance</span>
                  <span className="text-lg font-bold text-emerald-600">{formatCurrency(bank.opening_balance)}</span>
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-lg max-h-[90dvh] overflow-y-auto [&>*]:min-w-0" style={{ width: 'min(32rem, calc(100vw - 2rem))' }} data-testid="bank-form-dialog">
          <DialogHeader><DialogTitle>{editBank ? 'Edit Bank Account' : 'New Bank Account'}</DialogTitle></DialogHeader>
          <div className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 [&>*]:min-w-0">
              <div className="sm:col-span-2 space-y-2"><Label>Bank Name *</Label><Input value={form.bank_name} onChange={(e) => setForm({ ...form, bank_name: e.target.value })} placeholder="e.g., State Bank of India" data-testid="bank-name" /></div>
              <div className="sm:col-span-2 space-y-2"><Label>Account Name</Label><Input value={form.account_name} onChange={(e) => setForm({ ...form, account_name: e.target.value })} placeholder="Account holder name" data-testid="bank-acc-name" /></div>
              <div className="space-y-2"><Label>Account No *</Label><Input value={form.account_no} onChange={(e) => setForm({ ...form, account_no: e.target.value })} placeholder="Account number" data-testid="bank-acc-no" /></div>
              <div className="space-y-2"><Label>IFSC Code *</Label><Input value={form.ifsc_code} onChange={(e) => setForm({ ...form, ifsc_code: e.target.value })} placeholder="e.g., SBIN0001234" data-testid="bank-ifsc" /></div>
              <div className="space-y-2"><Label>Branch</Label><Input value={form.branch} onChange={(e) => setForm({ ...form, branch: e.target.value })} placeholder="Branch name" data-testid="bank-branch" /></div>
              <div className="space-y-2"><Label>Opening Balance</Label><Input type="number" step="0.01" value={form.opening_balance} onChange={(e) => setForm({ ...form, opening_balance: parseFloat(e.target.value) || 0 })} data-testid="bank-balance" /></div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)} data-testid="bank-cancel-btn">Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary" data-testid="save-bank-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editBank ? 'Update' : 'Create'}</>}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      </div>
    </div>
  );
};

export default BanksPage;
