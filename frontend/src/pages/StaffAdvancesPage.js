import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { advanceAPI, partyAPI, bankAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Wallet, Save, Loader2, ArrowDownRight } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Switch } from '../components/ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';

const StaffAdvancesPage = () => {
  const { hasPermission } = useAuth();
  const [advances, setAdvances] = useState([]);
  const [loading, setLoading] = useState(true);
  const [staffParties, setStaffParties] = useState([]);
  const [banks, setBanks] = useState([]);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [settleDialog, setSettleDialog] = useState(false);
  const [saving, setSaving] = useState(false);
  const [selectedAdvance, setSelectedAdvance] = useState(null);
  const [form, setForm] = useState({ advance_date: new Date().toISOString().split('T')[0], staff_party_id: '', amount: 0, bank_account_id: '', is_cash: true, purpose: '', remarks: '' });
  const [settleForm, setSettleForm] = useState({ settlement_date: new Date().toISOString().split('T')[0], amount: 0, remarks: '' });

  useEffect(() => { loadData(); }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [advRes, staffRes, bankRes] = await Promise.all([advanceAPI.getAdvances(), partyAPI.getParties('staff'), bankAPI.getBankAccounts()]);
      setAdvances(advRes.data.advances || []); setStaffParties(staffRes.data.parties || []); setBanks(bankRes.data.bank_accounts || []);
    } catch { toast.error('Failed to load data'); }
    finally { setLoading(false); }
  };

  const handleCreate = async () => {
    if (!form.staff_party_id) { toast.error('Select staff'); return; }
    if (form.amount <= 0) { toast.error('Enter amount'); return; }
    setSaving(true);
    try { await advanceAPI.createAdvance(form); toast.success('Advance created!'); setDialogOpen(false); loadData(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setSaving(false); }
  };

  const openSettle = (adv) => {
    setSelectedAdvance(adv);
    setSettleForm({ settlement_date: new Date().toISOString().split('T')[0], amount: adv.amount - (adv.settled_amount || 0), remarks: '' });
    setSettleDialog(true);
  };

  const handleSettle = async () => {
    if (settleForm.amount <= 0) { toast.error('Enter amount'); return; }
    setSaving(true);
    try {
      const res = await advanceAPI.settleAdvance(selectedAdvance.id, settleForm);
      toast.success(res.data.message); setSettleDialog(false); loadData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setSaving(false); }
  };

  const getStatusBadge = (s) => ({ outstanding: 'bg-red-100 text-red-700', settled: 'bg-emerald-100 text-emerald-700', partially_settled: 'bg-yellow-100 text-yellow-700' }[s] || 'bg-slate-100 text-slate-700');

  return (
    <div className="space-y-6 animate-slide-in">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div><h1 className="text-2xl font-bold text-slate-800" data-testid="advances-title">Staff Advances</h1><p className="text-slate-500 mt-1">Manage advances and settlements</p></div>
        {hasPermission('advance_create') && (
          <Button onClick={() => { setForm({ advance_date: new Date().toISOString().split('T')[0], staff_party_id: '', amount: 0, bank_account_id: '', is_cash: true, purpose: '', remarks: '' }); setDialogOpen(true); }} className="btn-glossy-accent" data-testid="new-advance-btn"><Plus className="w-5 h-5 mr-2" />New Advance</Button>
        )}
      </div>

      {loading ? (
        <div className="flex justify-center py-20"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>
      ) : advances.length === 0 ? (
        <div className="glass-card p-16 text-center"><Wallet className="w-16 h-16 mx-auto text-slate-300 mb-4" /><p className="text-slate-500">No staff advances</p></div>
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full table-glossy">
              <thead><tr><th>Advance No</th><th>Date</th><th>Staff</th><th>Purpose</th><th>Mode</th><th className="text-right">Amount</th><th className="text-right">Settled</th><th className="text-right">Remaining</th><th>Status</th><th>Actions</th></tr></thead>
              <tbody>
                {advances.map(adv => {
                  const remaining = adv.amount - (adv.settled_amount || 0);
                  return (
                    <tr key={adv.id} data-testid={`advance-row-${adv.id}`}>
                      <td className="font-medium text-slate-800">{adv.advance_no}</td>
                      <td>{formatDate(adv.advance_date)}</td>
                      <td>{adv.staff_name || '-'}</td>
                      <td className="max-w-36 truncate">{adv.purpose || '-'}</td>
                      <td>{adv.is_cash ? 'Cash' : 'Bank'}</td>
                      <td className="text-right font-medium">{formatCurrency(adv.amount)}</td>
                      <td className="text-right text-emerald-600">{formatCurrency(adv.settled_amount || 0)}</td>
                      <td className="text-right font-bold text-red-600">{formatCurrency(Math.max(0, remaining))}</td>
                      <td><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${getStatusBadge(adv.status)}`}>{adv.status?.replace('_', ' ')}</span></td>
                      <td>
                        {adv.status !== 'settled' && hasPermission('advance_create') && (
                          <Button size="sm" variant="outline" className="text-emerald-600" onClick={() => openSettle(adv)} data-testid={`settle-${adv.id}`}>
                            <ArrowDownRight className="w-3 h-3 mr-1" />Settle
                          </Button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* New Advance Dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader><DialogTitle>New Staff Advance</DialogTitle></DialogHeader>
          <div className="space-y-4"><div className="grid grid-cols-2 gap-4">
            <div className="space-y-2"><Label>Date *</Label><Input type="date" value={form.advance_date} onChange={(e) => setForm({ ...form, advance_date: e.target.value })} className="input-glossy" required data-testid="advance-date" /></div>
            <div className="space-y-2"><Label>Staff *</Label><Select value={form.staff_party_id} onValueChange={(v) => setForm({ ...form, staff_party_id: v })}><SelectTrigger data-testid="advance-staff"><SelectValue placeholder="Select staff" /></SelectTrigger><SelectContent>{staffParties.map(p => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}</SelectContent></Select></div>
            <div className="space-y-2"><Label>Amount *</Label><Input type="number" step="0.01" value={form.amount} onChange={(e) => setForm({ ...form, amount: parseFloat(e.target.value) || 0 })} data-testid="advance-amount" /></div>
            <div className="space-y-2 flex items-end gap-3"><div><Label>Cash</Label><Switch checked={form.is_cash} onCheckedChange={(v) => setForm({ ...form, is_cash: v })} /></div></div>
            <div className="col-span-2 space-y-2"><Label>Purpose</Label><Input value={form.purpose} onChange={(e) => setForm({ ...form, purpose: e.target.value })} placeholder="Purpose of advance" data-testid="advance-purpose" /></div>
            <div className="col-span-2 space-y-2"><Label>Remarks</Label><Textarea value={form.remarks} onChange={(e) => setForm({ ...form, remarks: e.target.value })} rows={2} /></div>
          </div></div>
          <DialogFooter><Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button><Button onClick={handleCreate} disabled={saving} className="btn-glossy-accent" data-testid="save-advance-btn">{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Create</>}</Button></DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Settlement Dialog */}
      <Dialog open={settleDialog} onOpenChange={setSettleDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader><DialogTitle>Settle Advance</DialogTitle></DialogHeader>
          <div className="space-y-4">
            <div className="p-3 bg-slate-50 rounded-lg">
              <p className="text-sm text-slate-500">{selectedAdvance?.advance_no} - {selectedAdvance?.staff_name}</p>
              <div className="flex justify-between mt-2"><span className="text-sm">Total: {formatCurrency(selectedAdvance?.amount)}</span><span className="text-sm">Settled: {formatCurrency(selectedAdvance?.settled_amount || 0)}</span></div>
              <p className="text-lg font-bold text-red-600 mt-1">Remaining: {formatCurrency(Math.max(0, (selectedAdvance?.amount || 0) - (selectedAdvance?.settled_amount || 0)))}</p>
            </div>
            <div className="space-y-2"><Label>Settlement Date *</Label><Input type="date" value={settleForm.settlement_date} onChange={(e) => setSettleForm({ ...settleForm, settlement_date: e.target.value })} className="input-glossy" data-testid="settle-date" /></div>
            <div className="space-y-2"><Label>Settlement Amount *</Label><Input type="number" step="0.01" value={settleForm.amount} onChange={(e) => setSettleForm({ ...settleForm, amount: parseFloat(e.target.value) || 0 })} data-testid="settle-amount" /></div>
            <div className="space-y-2"><Label>Remarks</Label><Input value={settleForm.remarks} onChange={(e) => setSettleForm({ ...settleForm, remarks: e.target.value })} placeholder="Optional" /></div>
          </div>
          <DialogFooter><Button variant="outline" onClick={() => setSettleDialog(false)}>Cancel</Button><Button onClick={handleSettle} disabled={saving} className="btn-glossy-primary" data-testid="confirm-settle-btn">{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Settle</>}</Button></DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default StaffAdvancesPage;
