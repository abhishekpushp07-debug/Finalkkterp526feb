import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { loanAPI, partyAPI, bankAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Landmark, Save, Loader2, ChevronDown, ChevronUp, DollarSign } from 'lucide-react';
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
  const [interestDialog, setInterestDialog] = useState(false);
  const [saving, setSaving] = useState(false);
  const [selectedLoan, setSelectedLoan] = useState(null);
  const [interestEntries, setInterestEntries] = useState(null);
  const [expandedLoan, setExpandedLoan] = useState(null);
  const [form, setForm] = useState({ lender_party_id: '', principal_amount: 0, interest_rate: 0, start_date: new Date().toISOString().split('T')[0], end_date: '', repayment_terms: '', bank_account_id: '', remarks: '' });
  const [intForm, setIntForm] = useState({ period_label: '', interest_due: 0, interest_paid: 0, remarks: '' });

  useEffect(() => { loadData(); }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [loansRes, partiesRes, banksRes] = await Promise.all([loanAPI.getLoans(), partyAPI.getParties('lender'), bankAPI.getBankAccounts()]);
      setLoans(loansRes.data.loans || []); setParties(partiesRes.data.parties || []); setBanks(banksRes.data.bank_accounts || []);
    } catch { toast.error('Failed to load data'); }
    finally { setLoading(false); }
  };

  const handleCreate = async () => {
    if (!form.lender_party_id) { toast.error('Select a lender'); return; }
    if (form.principal_amount <= 0) { toast.error('Enter principal amount'); return; }
    setSaving(true);
    try { await loanAPI.createLoan(form); toast.success('Loan created!'); setDialogOpen(false); loadData(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setSaving(false); }
  };

  const loadInterestEntries = async (loanId) => {
    if (expandedLoan === loanId) { setExpandedLoan(null); setInterestEntries(null); return; }
    try {
      const res = await loanAPI.getInterestEntries(loanId);
      setInterestEntries(res.data); setExpandedLoan(loanId);
    } catch { toast.error('Failed to load entries'); }
  };

  const openInterestDialog = (loan) => {
    setSelectedLoan(loan);
    setIntForm({ period_label: '', interest_due: 0, interest_paid: 0, remarks: '' });
    setInterestDialog(true);
  };

  const handleCreateInterest = async () => {
    if (!intForm.period_label) { toast.error('Enter period label'); return; }
    if (intForm.interest_due <= 0 && intForm.interest_paid <= 0) { toast.error('Enter amounts'); return; }
    setSaving(true);
    try {
      await loanAPI.createInterestEntry(selectedLoan.id, intForm);
      toast.success('Interest entry added!'); setInterestDialog(false);
      loadInterestEntries(selectedLoan.id);
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setSaving(false); }
  };

  const getStatusColor = (s) => ({ due: 'bg-red-100 text-red-700', paid: 'bg-emerald-100 text-emerald-700', advance: 'bg-sky-100 text-sky-700' }[s] || 'bg-slate-100 text-slate-700');

  return (
    <div className="space-y-6 animate-slide-in">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div><h1 className="text-2xl font-bold text-slate-800" data-testid="loans-title">Loans & Interest</h1><p className="text-slate-500 mt-1">Manage loans and track interest</p></div>
        {hasPermission('loan_manage') && (
          <Button onClick={() => { setForm({ lender_party_id: '', principal_amount: 0, interest_rate: 0, start_date: new Date().toISOString().split('T')[0], end_date: '', repayment_terms: '', bank_account_id: '', remarks: '' }); setDialogOpen(true); }} className="btn-glossy-primary" data-testid="new-loan-btn"><Plus className="w-5 h-5 mr-2" />New Loan</Button>
        )}
      </div>

      {loading ? (
        <div className="flex justify-center py-20"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>
      ) : loans.length === 0 ? (
        <div className="glass-card p-16 text-center"><Landmark className="w-16 h-16 mx-auto text-slate-300 mb-4" /><p className="text-slate-500">No loans recorded</p></div>
      ) : (
        <div className="space-y-4">
          {loans.map(loan => (
            <div key={loan.id} className="glass-card overflow-hidden" data-testid={`loan-card-${loan.id}`}>
              <div className="p-6">
                <div className="flex items-start justify-between mb-4">
                  <div><h3 className="text-lg font-bold text-slate-800">{loan.loan_no}</h3><p className="text-sm text-slate-500">{loan.lender_name || 'Lender'}</p></div>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${loan.status === 'active' ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-700'}`}>{loan.status}</span>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div><p className="text-slate-500">Principal</p><p className="text-lg font-bold text-slate-800">{formatCurrency(loan.principal_amount)}</p></div>
                  <div><p className="text-slate-500">Interest Rate</p><p className="text-lg font-bold text-sky-600">{loan.interest_rate}% p.a.</p></div>
                  <div><p className="text-slate-500">Start</p><p className="font-medium">{formatDate(loan.start_date)}</p></div>
                  <div><p className="text-slate-500">End</p><p className="font-medium">{loan.end_date ? formatDate(loan.end_date) : 'Open'}</p></div>
                </div>
                <div className="flex items-center gap-3 mt-4 pt-4 border-t border-slate-100">
                  <Button variant="outline" size="sm" onClick={() => loadInterestEntries(loan.id)} data-testid={`toggle-interest-${loan.id}`}>
                    {expandedLoan === loan.id ? <ChevronUp className="w-4 h-4 mr-1" /> : <ChevronDown className="w-4 h-4 mr-1" />}
                    Interest Entries
                  </Button>
                  {hasPermission('loan_manage') && (
                    <Button variant="outline" size="sm" className="text-sky-600" onClick={() => openInterestDialog(loan)} data-testid={`add-interest-${loan.id}`}>
                      <Plus className="w-4 h-4 mr-1" />Add Interest Entry
                    </Button>
                  )}
                </div>
              </div>

              {expandedLoan === loan.id && interestEntries && (
                <div className="border-t border-slate-200 bg-slate-50/50">
                  <div className="p-4 grid grid-cols-4 gap-4 text-center text-sm">
                    <div><p className="text-slate-500">Total Due</p><p className="font-bold text-red-600">{formatCurrency(interestEntries.summary?.total_due)}</p></div>
                    <div><p className="text-slate-500">Total Paid</p><p className="font-bold text-emerald-600">{formatCurrency(interestEntries.summary?.total_paid)}</p></div>
                    <div><p className="text-slate-500">Balance</p><p className="font-bold text-slate-800">{formatCurrency(Math.abs(interestEntries.summary?.balance || 0))}</p></div>
                    <div><p className="text-slate-500">Status</p><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${getStatusColor(interestEntries.summary?.status)}`}>{interestEntries.summary?.status}</span></div>
                  </div>
                  {interestEntries.entries?.length > 0 && (
                    <div className="overflow-x-auto">
                      <table className="w-full table-glossy">
                        <thead><tr><th>Entry</th><th>Period</th><th className="text-right">Due</th><th className="text-right">Paid</th><th className="text-right">Balance</th><th>Status</th></tr></thead>
                        <tbody>
                          {interestEntries.entries.map(e => (
                            <tr key={e.id}>
                              <td className="font-medium text-slate-800">{e.entry_no}</td>
                              <td>{e.period_label}</td>
                              <td className="text-right text-red-600">{formatCurrency(e.interest_due)}</td>
                              <td className="text-right text-emerald-600">{formatCurrency(e.interest_paid)}</td>
                              <td className="text-right font-medium">{formatCurrency(Math.abs(e.balance))}</td>
                              <td><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${getStatusColor(e.status)}`}>{e.status}</span></td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                  {(!interestEntries.entries || interestEntries.entries.length === 0) && (
                    <p className="text-center text-sm text-slate-400 py-4">No interest entries yet</p>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* New Loan Dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader><DialogTitle>New Loan</DialogTitle></DialogHeader>
          <div className="space-y-4"><div className="grid grid-cols-2 gap-4">
            <div className="col-span-2 space-y-2"><Label>Lender *</Label><Select value={form.lender_party_id} onValueChange={(v) => setForm({ ...form, lender_party_id: v })}><SelectTrigger data-testid="loan-lender"><SelectValue placeholder="Select lender" /></SelectTrigger><SelectContent>{parties.map(p => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}</SelectContent></Select>{parties.length === 0 && <p className="text-xs text-yellow-600">Add lender parties first</p>}</div>
            <div className="space-y-2"><Label>Principal *</Label><Input type="number" step="0.01" value={form.principal_amount} onChange={(e) => setForm({ ...form, principal_amount: parseFloat(e.target.value) || 0 })} data-testid="loan-principal" /></div>
            <div className="space-y-2"><Label>Rate (% p.a.) *</Label><Input type="number" step="0.01" value={form.interest_rate} onChange={(e) => setForm({ ...form, interest_rate: parseFloat(e.target.value) || 0 })} data-testid="loan-rate" /></div>
            <div className="space-y-2"><Label>Start Date *</Label><Input type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} className="input-glossy" required /></div>
            <div className="space-y-2"><Label>End Date</Label><Input type="date" value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} className="input-glossy" /></div>
            <div className="col-span-2 space-y-2"><Label>Remarks</Label><Textarea value={form.remarks} onChange={(e) => setForm({ ...form, remarks: e.target.value })} rows={2} /></div>
          </div></div>
          <DialogFooter><Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button><Button onClick={handleCreate} disabled={saving} className="btn-glossy-primary" data-testid="save-loan-btn">{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Create</>}</Button></DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Interest Entry Dialog */}
      <Dialog open={interestDialog} onOpenChange={setInterestDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader><DialogTitle>Add Interest Entry</DialogTitle></DialogHeader>
          <div className="space-y-4">
            <div className="p-3 bg-slate-50 rounded-lg"><p className="text-sm text-slate-500">Loan: {selectedLoan?.loan_no}</p><p className="font-medium">{selectedLoan?.lender_name} - {formatCurrency(selectedLoan?.principal_amount)}</p></div>
            <div className="space-y-2"><Label>Period (e.g. "Jan 2026", "Q1 FY26") *</Label><Input value={intForm.period_label} onChange={(e) => setIntForm({ ...intForm, period_label: e.target.value })} placeholder="Jan 2026" data-testid="interest-period" /></div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2"><Label>Interest Due (₹) *</Label><Input type="number" step="0.01" value={intForm.interest_due} onChange={(e) => setIntForm({ ...intForm, interest_due: parseFloat(e.target.value) || 0 })} data-testid="interest-due" /></div>
              <div className="space-y-2"><Label>Interest Paid (₹) *</Label><Input type="number" step="0.01" value={intForm.interest_paid} onChange={(e) => setIntForm({ ...intForm, interest_paid: parseFloat(e.target.value) || 0 })} data-testid="interest-paid" /></div>
            </div>
            {(intForm.interest_due > 0 || intForm.interest_paid > 0) && (
              <div className={`p-3 rounded-lg text-center ${intForm.interest_paid >= intForm.interest_due ? (intForm.interest_paid > intForm.interest_due ? 'bg-sky-50 border border-sky-200' : 'bg-emerald-50 border border-emerald-200') : 'bg-red-50 border border-red-200'}`}>
                <p className="text-sm text-slate-500">Balance</p>
                <p className="text-xl font-bold">{formatCurrency(Math.abs(intForm.interest_due - intForm.interest_paid))}</p>
                <p className="text-xs">{intForm.interest_paid >= intForm.interest_due ? (intForm.interest_paid > intForm.interest_due ? 'Advance' : 'Fully Paid') : 'Amount Due'}</p>
              </div>
            )}
            <div className="space-y-2"><Label>Remarks</Label><Input value={intForm.remarks} onChange={(e) => setIntForm({ ...intForm, remarks: e.target.value })} placeholder="Optional" /></div>
          </div>
          <DialogFooter><Button variant="outline" onClick={() => setInterestDialog(false)}>Cancel</Button><Button onClick={handleCreateInterest} disabled={saving} className="btn-glossy-primary" data-testid="save-interest-btn">{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Save Entry</>}</Button></DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default LoansPage;
