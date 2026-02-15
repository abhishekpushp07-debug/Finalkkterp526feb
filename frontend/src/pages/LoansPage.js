import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { loanAPI, partyAPI, bankAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Landmark, Save, Loader2, Percent } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';

const LoansPage = () => {
  const { hasPermission } = useAuth();
  const [loans, setLoans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [parties, setParties] = useState([]);
  const [banks, setBanks] = useState([]);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    lender_party_id: '', principal_amount: 0, interest_rate: 0,
    start_date: new Date().toISOString().split('T')[0], end_date: '', repayment_terms: '',
    bank_account_id: '', remarks: ''
  });

  useEffect(() => { loadData(); }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [loansRes, partiesRes, banksRes] = await Promise.all([
        loanAPI.getLoans(), partyAPI.getParties('lender'), bankAPI.getBankAccounts()
      ]);
      setLoans(loansRes.data.loans || []);
      setParties(partiesRes.data.parties || []);
      setBanks(banksRes.data.bank_accounts || []);
    } catch { toast.error('Failed to load data'); }
    finally { setLoading(false); }
  };

  const handleCreate = async () => {
    if (!form.lender_party_id) { toast.error('Select a lender'); return; }
    if (form.principal_amount <= 0) { toast.error('Enter principal amount'); return; }
    setSaving(true);
    try {
      await loanAPI.createLoan(form);
      toast.success('Loan created!');
      setDialogOpen(false);
      loadData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to create loan'); }
    finally { setSaving(false); }
  };

  return (
    <div className="space-y-6 animate-slide-in">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="loans-title">Loans & Interest</h1>
          <p className="text-slate-500 mt-1">Manage loans and track interest accrual</p>
        </div>
        {hasPermission('loan_manage') && (
          <Button onClick={() => { setForm({ lender_party_id: '', principal_amount: 0, interest_rate: 0, start_date: new Date().toISOString().split('T')[0], end_date: '', repayment_terms: '', bank_account_id: '', remarks: '' }); setDialogOpen(true); }} className="btn-glossy-primary" data-testid="new-loan-btn">
            <Plus className="w-5 h-5 mr-2" />New Loan
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex justify-center py-20"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>
      ) : loans.length === 0 ? (
        <div className="glass-card p-16 text-center"><Landmark className="w-16 h-16 mx-auto text-slate-300 mb-4" /><p className="text-slate-500">No loans recorded</p></div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {loans.map(loan => (
            <div key={loan.id} className="glass-card p-6" data-testid={`loan-card-${loan.id}`}>
              <div className="flex items-start justify-between mb-4">
                <div><h3 className="text-lg font-bold text-slate-800">{loan.loan_no}</h3><p className="text-sm text-slate-500">{loan.lender_name || 'Lender'}</p></div>
                <span className={`px-2 py-1 rounded-full text-xs font-medium ${loan.status === 'active' ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-700'}`}>{loan.status}</span>
              </div>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div><p className="text-slate-500">Principal</p><p className="text-lg font-bold text-slate-800">{formatCurrency(loan.principal_amount)}</p></div>
                <div><p className="text-slate-500">Interest Rate</p><p className="text-lg font-bold text-sky-600">{loan.interest_rate}% p.a.</p></div>
                <div><p className="text-slate-500">Start Date</p><p className="font-medium">{formatDate(loan.start_date)}</p></div>
                <div><p className="text-slate-500">End Date</p><p className="font-medium">{loan.end_date ? formatDate(loan.end_date) : 'Open'}</p></div>
              </div>
              {loan.remarks && <p className="mt-3 text-sm text-slate-500 pt-3 border-t border-slate-100">{loan.remarks}</p>}
            </div>
          ))}
        </div>
      )}

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader><DialogTitle>New Loan</DialogTitle></DialogHeader>
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 space-y-2"><Label>Lender *</Label>
                <Select value={form.lender_party_id} onValueChange={(v) => setForm({ ...form, lender_party_id: v })}><SelectTrigger data-testid="loan-lender"><SelectValue placeholder="Select lender" /></SelectTrigger>
                  <SelectContent>{parties.map(p => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}</SelectContent>
                </Select>
                {parties.length === 0 && <p className="text-xs text-yellow-600">Add lender parties in Settings &gt; Parties first</p>}
              </div>
              <div className="space-y-2"><Label>Principal Amount *</Label><Input type="number" step="0.01" value={form.principal_amount} onChange={(e) => setForm({ ...form, principal_amount: parseFloat(e.target.value) || 0 })} data-testid="loan-principal" /></div>
              <div className="space-y-2"><Label>Interest Rate (% p.a.) *</Label><Input type="number" step="0.01" value={form.interest_rate} onChange={(e) => setForm({ ...form, interest_rate: parseFloat(e.target.value) || 0 })} data-testid="loan-rate" /></div>
              <div className="space-y-2"><Label>Start Date *</Label><Input type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} className="input-glossy" required data-testid="loan-start" /></div>
              <div className="space-y-2"><Label>End Date</Label><Input type="date" value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} className="input-glossy" /></div>
              <div className="col-span-2 space-y-2"><Label>Bank Account</Label>
                <Select value={form.bank_account_id || "none"} onValueChange={(v) => setForm({ ...form, bank_account_id: v === "none" ? "" : v })}><SelectTrigger><SelectValue placeholder="Select bank" /></SelectTrigger>
                  <SelectContent><SelectItem value="none">-- None --</SelectItem>{banks.map(b => <SelectItem key={b.id} value={b.id}>{b.bank_name} - ...{b.account_no.slice(-4)}</SelectItem>)}</SelectContent>
                </Select></div>
              <div className="col-span-2 space-y-2"><Label>Remarks</Label><Textarea value={form.remarks} onChange={(e) => setForm({ ...form, remarks: e.target.value })} placeholder="Repayment terms, notes..." rows={2} /></div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleCreate} disabled={saving} className="btn-glossy-primary" data-testid="save-loan-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Create Loan</>}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default LoansPage;
