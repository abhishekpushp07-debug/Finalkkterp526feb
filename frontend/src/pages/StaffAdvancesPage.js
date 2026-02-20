import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { advanceAPI, bankAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Wallet, Save, Loader2, ArrowDownRight, Filter } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Switch } from '../components/ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { ServerSelect } from '../components/ServerSelect';
import { ReportModal, ReportModalBtn } from '../components/ReportModal.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { toast } from 'sonner';

const StaffAdvancesPage = () => {
  const { hasPermission } = useAuth();
  const [advances, setAdvances] = useState([]);
  const [loading, setLoading] = useState(true);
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
      const [advRes, bankRes] = await Promise.all([advanceAPI.getAdvances(), bankAPI.getBankAccounts()]);
      setAdvances(advRes.data.advances || []); setBanks(bankRes.data.bank_accounts || []);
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

  const [statusFilter, setStatusFilter] = useState('');
  const [searchFilter, setSearchFilter] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const getStatusBadge = (s) => ({ outstanding: 'bg-red-100 text-red-700', settled: 'bg-emerald-100 text-emerald-700', partially_settled: 'bg-yellow-100 text-yellow-700' }[s] || 'bg-slate-100 text-slate-700');

  const filteredAdvances = advances.filter(adv => {
    if (statusFilter && adv.status !== statusFilter) return false;
    if (searchFilter && !adv.staff_name?.toLowerCase().includes(searchFilter.toLowerCase())) return false;
    if (dateFrom && adv.advance_date < dateFrom) return false;
    if (dateTo && adv.advance_date > dateTo) return false;
    return true;
  });

  const summaryPending = filteredAdvances.filter(a => a.status !== 'settled').reduce((s, a) => s + Math.max(0, a.amount - (a.settled_amount || 0)), 0);

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="staff-advances-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent="#7c3aed" shadow="124,58,237">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#7c3aed,#6d28d9)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(124,58,237,0.3)' }}>
                <Wallet style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="advances-title">Staff Advances</h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>
                  {filteredAdvances.length} advance{filteredAdvances.length !== 1 ? 's' : ''}
                  {summaryPending > 0 && <span style={{ color: '#e11d48', fontWeight: 700 }}> · ₹{(summaryPending/100000).toFixed(1)}L pending</span>}
                </p>
              </div>
            </div>
            {hasPermission('advance_create') && (
              <button onClick={() => { setForm({ advance_date: new Date().toISOString().split('T')[0], staff_party_id: '', amount: 0, bank_account_id: '', is_cash: true, purpose: '', remarks: '' }); setDialogOpen(true); }}
                data-testid="new-advance-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#7c3aed,#6d28d9)', border: 'none' }}>
                <Plus style={{ width: 13, height: 13 }} />New Advance
              </button>
            )}
          </div>
        </FloatCard>

        {/* Filters: Status + Staff search + Date (all client-side) */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'end' }}>
            <div style={{ minWidth: 180, flex: '1 1 180px' }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Search Staff</label>
              <input value={searchFilter} onChange={e => setSearchFilter(e.target.value)} placeholder="Staff name..."
                data-testid="advance-search"
                style={{ width: '100%', height: 36, paddingLeft: 10, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none', boxSizing: 'border-box' }} />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Status</label>
              <Select value={statusFilter || 'all'} onValueChange={v => setStatusFilter(v === 'all' ? '' : v)}>
                <SelectTrigger className="h-9 w-36" data-testid="advance-status-filter"><SelectValue placeholder="All" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All</SelectItem>
                  <SelectItem value="outstanding">Outstanding</SelectItem>
                  <SelectItem value="partially_settled">Partial</SelectItem>
                  <SelectItem value="settled">Settled</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>From</label>
              <input type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)} style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>To</label>
              <input type="date" value={dateTo} onChange={e => setDateTo(e.target.value)} style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
            </div>
          </div>
        </FloatCard>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: '#7c3aed', animation: 'spin 1s linear infinite' }} /></div>
      ) : filteredAdvances.length === 0 ? (
        <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent="#7c3aed" shadow="124,58,237">
          <div style={{ padding: '48px 20px', textAlign: 'center' }}>
            <Wallet style={{ width: 48, height: 48, color: '#94a3b8', margin: '0 auto 12px' }} />
            <p style={{ fontSize: 14, fontWeight: 700, color: '#0f172a' }}>No advances found</p>
          </div>
        </FloatCard>
      ) : (
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#7c3aed" shadow="124,58,237">
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ background: 'rgba(124,58,237,0.06)' }}>
                  {['Advance No','Date','Staff','Purpose','Mode','Amount','Settled','Remaining','Status','Actions'].map((h, i) => (
                    <th key={h} style={{ padding: '8px 12px', fontSize: 9, fontWeight: 800, color: '#7c3aed', textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: i > 4 && i < 8 ? 'right' : 'left', borderBottom: '2px solid rgba(124,58,237,0.1)', whiteSpace: 'nowrap' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filteredAdvances.map(adv => {
                  const remaining = adv.amount - (adv.settled_amount || 0);
                  return (
                    <tr key={adv.id} style={{ borderBottom: '1px solid rgba(124,58,237,0.06)' }} data-testid={`advance-row-${adv.id}`}>
                      <td style={{ padding: '8px 12px', fontFamily: 'monospace', fontWeight: 600, color: '#334155' }}>{adv.advance_no}</td>
                      <td style={{ padding: '8px 12px', color: '#64748b' }}>{formatDate(adv.advance_date)}</td>
                      <td style={{ padding: '8px 12px', fontWeight: 600, color: '#334155' }}>{adv.staff_name || '-'}</td>
                      <td style={{ padding: '8px 12px', color: '#64748b', maxWidth: 150 }}><span style={{ display: 'block', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{adv.purpose || '-'}</span></td>
                      <td style={{ padding: '8px 12px' }}><span style={{ padding: '2px 8px', borderRadius: 20, fontSize: 9, fontWeight: 700, background: adv.is_cash ? 'rgba(202,138,4,0.1)' : 'rgba(13,148,136,0.1)', color: adv.is_cash ? '#ca8a04' : '#0d9488' }}>{adv.is_cash ? 'Cash' : 'Bank'}</span></td>
                      <td style={{ padding: '8px 12px', textAlign: 'right', fontWeight: 600 }}>{formatCurrency(adv.amount)}</td>
                      <td style={{ padding: '8px 12px', textAlign: 'right', color: '#059669' }}>{formatCurrency(adv.settled_amount || 0)}</td>
                      <td style={{ padding: '8px 12px', textAlign: 'right', fontWeight: 700, color: remaining > 0 ? '#e11d48' : '#059669' }}>{formatCurrency(Math.max(0, remaining))}</td>
                      <td style={{ padding: '8px 12px' }}><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${getStatusBadge(adv.status)}`}>{adv.status?.replace('_', ' ')}</span></td>
                      <td style={{ padding: '8px 12px' }}>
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
        </FloatCard>
      )}

      {/* New Advance Modal — ReportModal wrapper only */}
      <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title="New Staff Advance" palette={PALETTE[1]} size="md" testId="new-advance-modal">
        <div className="space-y-4"><div className="grid grid-cols-2 gap-4">
          <div className="space-y-2"><Label>Date *</Label><Input type="date" value={form.advance_date} onChange={(e) => setForm({ ...form, advance_date: e.target.value })} required data-testid="advance-date" /></div>
          <div className="space-y-2"><Label>Staff *</Label><ServerSelect endpoint="/api/masters/smart/parties" params={{ party_type: 'staff' }} responseKey="parties" value={form.staff_party_id} onValueChange={(v) => setForm({ ...form, staff_party_id: v })} placeholder="Search staff..." testId="advance-staff" /></div>
          <div className="space-y-2"><Label>Amount *</Label><Input type="number" step="0.01" value={form.amount} onChange={(e) => setForm({ ...form, amount: parseFloat(e.target.value) || 0 })} data-testid="advance-amount" /></div>
          <div className="space-y-2 flex items-end gap-3"><div><Label>Cash</Label><Switch checked={form.is_cash} onCheckedChange={(v) => setForm({ ...form, is_cash: v })} /></div></div>
          <div className="col-span-2 space-y-2"><Label>Purpose</Label><Input value={form.purpose} onChange={(e) => setForm({ ...form, purpose: e.target.value })} placeholder="Purpose of advance" data-testid="advance-purpose" /></div>
          <div className="col-span-2 space-y-2"><Label>Remarks</Label><Textarea value={form.remarks} onChange={(e) => setForm({ ...form, remarks: e.target.value })} rows={2} /></div>
        </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleCreate} disabled={saving} data-testid="save-advance-btn" className="bg-violet-600 hover:bg-violet-700 text-white">{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Create</>}</Button>
          </div>
        </div>
      </ReportModal>

      {/* Settlement Modal — ReportModal wrapper only */}
      <ReportModal open={settleDialog} onClose={() => setSettleDialog(false)} title="Settle Advance" palette={PALETTE[3]} size="sm" testId="settle-advance-modal">
        <div className="space-y-4">
          <div style={{ padding: '12px', background: 'rgba(5,150,105,0.06)', borderRadius: 8 }}>
            <p style={{ fontSize: 12, color: '#64748b' }}>{selectedAdvance?.advance_no} - {selectedAdvance?.staff_name}</p>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 6 }}>
              <span style={{ fontSize: 12 }}>Total: {formatCurrency(selectedAdvance?.amount)}</span>
              <span style={{ fontSize: 12 }}>Settled: {formatCurrency(selectedAdvance?.settled_amount || 0)}</span>
            </div>
            <p style={{ fontSize: 14, fontWeight: 700, color: '#e11d48', marginTop: 4 }}>Remaining: {formatCurrency(Math.max(0, (selectedAdvance?.amount || 0) - (selectedAdvance?.settled_amount || 0)))}</p>
          </div>
          <div className="space-y-2"><Label>Settlement Date *</Label><Input type="date" value={settleForm.settlement_date} onChange={(e) => setSettleForm({ ...settleForm, settlement_date: e.target.value })} data-testid="settle-date" /></div>
          <div className="space-y-2"><Label>Settlement Amount *</Label><Input type="number" step="0.01" value={settleForm.amount} onChange={(e) => setSettleForm({ ...settleForm, amount: parseFloat(e.target.value) || 0 })} data-testid="settle-amount" /></div>
          <div className="space-y-2"><Label>Remarks</Label><Input value={settleForm.remarks} onChange={(e) => setSettleForm({ ...settleForm, remarks: e.target.value })} placeholder="Optional" /></div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setSettleDialog(false)}>Cancel</Button>
            <Button onClick={handleSettle} disabled={saving} data-testid="confirm-settle-btn" className="bg-emerald-600 hover:bg-emerald-700 text-white">{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Settle</>}</Button>
          </div>
        </div>
      </ReportModal>
      </div>
    </div>
  );
};

export default StaffAdvancesPage;
