import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { checkingAPI, formatCurrency, formatDate } from '../services/api';
import {
  CheckCircle, XCircle, AlertCircle, FileText, Receipt,
  CreditCard, Wallet, Clock, Filter, Timer
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import { useSite } from '../context/SiteContext';
import { Input } from '../components/ui/input';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { Search } from 'lucide-react';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { ReportModal } from '../components/ReportModal.jsx';

const COOLDOWN_SECONDS = 30;

const CheckingPage = () => {
  const { hasPermission } = useAuth();
  const { sites } = useSite();
  const [entries, setEntries] = useState([]);
  const [filteredEntries, setFilteredEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [moduleFilter, setModuleFilter] = useState('');
  const [siteFilter, setSiteFilter] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [amountMin, setAmountMin] = useState('');
  const [amountMax, setAmountMax] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [selectedEntry, setSelectedEntry] = useState(null);
  const [verifyDialog, setVerifyDialog] = useState(false);
  const [comment, setComment] = useState('');
  const [verifying, setVerifying] = useState(false);
  const [now, setNow] = useState(Date.now());

  // Tick every second for countdown timers
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadEntries(); }, [moduleFilter]);

  // Client-side advanced filtering
  useEffect(() => {
    let result = [...entries];
    if (siteFilter.length) result = result.filter(e => siteFilter.includes(e.site_id));
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      result = result.filter(e =>
        (e.ref_no || '').toLowerCase().includes(q) ||
        (e.party_name || '').toLowerCase().includes(q) ||
        (e.site_name || '').toLowerCase().includes(q) ||
        (e.description || '').toLowerCase().includes(q) ||
        (e.remarks || '').toLowerCase().includes(q)
      );
    }
    if (dateFrom) result = result.filter(e => (e.date || '') >= dateFrom);
    if (dateTo) result = result.filter(e => (e.date || '') <= dateTo);
    if (amountMin) result = result.filter(e => (e.amount || 0) >= parseFloat(amountMin));
    if (amountMax) result = result.filter(e => (e.amount || 0) <= parseFloat(amountMax));
    setFilteredEntries(result);
  }, [entries, siteFilter, searchQuery, dateFrom, dateTo, amountMin, amountMax]);

  const loadEntries = async () => {
    setLoading(true);
    try {
      const response = await checkingAPI.getPendingEntries(moduleFilter || undefined);
      setEntries(response.data.entries || []);
    } catch {
      toast.error('Failed to load pending entries');
    } finally { setLoading(false); }
  };

  const getModuleIcon = (module) => {
    const map = { challans: FileText, bills: Receipt, payments: CreditCard, expenses: Wallet };
    return map[module] || Clock;
  };

  const getModuleColor = (module) => {
    const map = { challans: 'bg-sky-100 text-sky-700', bills: 'bg-pink-100 text-pink-700', payments: 'bg-emerald-100 text-emerald-700', expenses: 'bg-yellow-100 text-yellow-700' };
    return map[module] || 'bg-slate-100 text-slate-700';
  };

  const getCooldownRemaining = (entry) => {
    const createdAt = entry.created_at;
    if (!createdAt) return 0;
    try {
      const createdMs = new Date(createdAt).getTime();
      const elapsed = (now - createdMs) / 1000;
      return Math.max(0, Math.ceil(COOLDOWN_SECONDS - elapsed));
    } catch { return 0; }
  };

  const handleVerify = async (status) => {
    if (!selectedEntry) return;
    const remaining = getCooldownRemaining(selectedEntry);
    if (remaining > 0) {
      toast.error(`Verification allowed after ${remaining} seconds`);
      return;
    }
    setVerifying(true);
    try {
      await checkingAPI.verifyEntry(selectedEntry._module, selectedEntry.id, {
        checked_status: status,
        comment: comment || null
      });
      toast.success(`Entry marked as ${status}`);
      setVerifyDialog(false);
      setSelectedEntry(null);
      setComment('');
      loadEntries();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to verify entry');
    } finally { setVerifying(false); }
  };

  const openVerifyDialog = (entry) => {
    setSelectedEntry(entry);
    setComment('');
    setVerifyDialog(true);
  };

  const getEntryNumber = (entry) => entry.challan_no || entry.bill_no || entry.payment_no || entry.expense_no || entry.receipt_no || '-';
  const getEntryAmount = (entry) => entry.total_amount || entry.amount || entry.net_amount || 0;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="checking-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-800">Checking Dashboard</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">Verify and approve pending entries</p>
        </div>
        <div className="flex items-center gap-2">
          <AlertCircle className="w-5 h-5 text-red-500" />
          <span className="text-lg font-semibold text-slate-800">{entries.length} Unchecked</span>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white border border-slate-200 rounded-xl p-3 sm:p-4 space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <Select value={moduleFilter || "all"} onValueChange={v => setModuleFilter(v === "all" ? "" : v)}>
            <SelectTrigger className="w-full sm:w-48 h-9" data-testid="filter-module"><SelectValue placeholder="All Modules" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Modules</SelectItem>
              <SelectItem value="challans">Challans</SelectItem>
              <SelectItem value="bills">Bills</SelectItem>
              <SelectItem value="payments">Payments</SelectItem>
              <SelectItem value="expenses">Expenses</SelectItem>
              <SelectItem value="govt_receipts">Receipts</SelectItem>
            </SelectContent>
          </Select>
          <MultiSelectDropdown
            options={(sites || []).map(s => ({ value: s.id, label: s.name }))}
            selected={siteFilter}
            onChange={setSiteFilter}
            placeholder="All Sites"
            allLabel="All Sites"
            className="w-full sm:w-48"
            data-testid="filter-site"
          />
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input value={searchQuery} onChange={e => setSearchQuery(e.target.value)} placeholder="Search ref no, party, site..." className="pl-9 h-9" data-testid="filter-search" />
          </div>
          <Button variant="outline" className="h-9" onClick={() => setShowAdvanced(!showAdvanced)}>
            <Filter className="w-4 h-4 mr-1" />{showAdvanced ? 'Less' : 'More'}
          </Button>
          <Button variant="outline" className="h-9" onClick={loadEntries}><Filter className="w-4 h-4 mr-1" />Refresh</Button>
        </div>
        {showAdvanced && (
          <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-slate-100">
            <div><label className="text-xs text-slate-500">From Date</label><Input type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)} className="h-9 w-36" data-testid="filter-date-from" /></div>
            <div><label className="text-xs text-slate-500">To Date</label><Input type="date" value={dateTo} onChange={e => setDateTo(e.target.value)} className="h-9 w-36" data-testid="filter-date-to" /></div>
            <div><label className="text-xs text-slate-500">Min Amount</label><Input type="number" value={amountMin} onChange={e => setAmountMin(e.target.value)} placeholder="0" className="h-9 w-28" data-testid="filter-amount-min" /></div>
            <div><label className="text-xs text-slate-500">Max Amount</label><Input type="number" value={amountMax} onChange={e => setAmountMax(e.target.value)} placeholder="No limit" className="h-9 w-28" data-testid="filter-amount-max" /></div>
            <Button variant="ghost" size="sm" onClick={() => { setSiteFilter(''); setSearchQuery(''); setDateFrom(''); setDateTo(''); setAmountMin(''); setAmountMax(''); }}>Clear All</Button>
          </div>
        )}
        {(siteFilter.length || searchQuery || dateFrom || dateTo || amountMin || amountMax) && (
          <p className="text-xs text-slate-500">Showing {filteredEntries.length} of {entries.length} entries</p>
        )}
      </div>

      {/* Entries */}
      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
        </div>
      ) : entries.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-16 text-center">
          <CheckCircle className="w-16 h-16 mx-auto text-emerald-400 mb-4" />
          <h2 className="text-xl font-bold text-slate-800 mb-2">All Caught Up!</h2>
          <p className="text-slate-500">No unchecked entries pending verification.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {entries.map(entry => {
            const Icon = getModuleIcon(entry._module);
            const cooldown = getCooldownRemaining(entry);
            const isLocked = cooldown > 0;
            return (
              <div
                key={`${entry._module}-${entry.id}`}
                className="bg-white border border-slate-200 rounded-xl p-4 border-l-4 border-l-red-400 hover:shadow-md transition-all"
                data-testid={`entry-${entry.id}`}
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div className={`w-10 h-10 sm:w-12 sm:h-12 rounded-xl flex items-center justify-center shrink-0 ${getModuleColor(entry._module)}`}>
                      <Icon className="w-5 h-5 sm:w-6 sm:h-6" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className={`px-2 py-0.5 rounded text-xs font-medium uppercase ${getModuleColor(entry._module)}`}>
                          {entry._module.replace('_', ' ')}
                        </span>
                        <span className="text-xs text-amber-600 font-medium bg-amber-50 px-1.5 py-0.5 rounded">Unchecked</span>
                        {isLocked && (
                          <span className="inline-flex items-center gap-1 text-xs text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded" data-testid={`cooldown-${entry.id}`}>
                            <Timer className="w-3 h-3" />{cooldown}s
                          </span>
                        )}
                      </div>
                      <h3 className="font-semibold text-slate-800 mt-1">{getEntryNumber(entry)}</h3>
                      <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 mt-0.5 text-xs text-slate-500">
                        <span>{formatDate(entry.created_at)}</span>
                        {entry.site_name && <span>{entry.site_name}</span>}
                        {entry.party_name && <span>{entry.party_name}</span>}
                      </div>
                      {entry.remarks && (
                        <p className="text-xs text-slate-400 italic mt-1 truncate max-w-[400px]" data-testid={`remarks-${entry.id}`}>
                          {entry.remarks}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-3 ml-13 sm:ml-0">
                    <div className="text-right">
                      <p className="text-xl sm:text-2xl font-bold text-slate-800">{formatCurrency(getEntryAmount(entry))}</p>
                    </div>
                    {hasPermission('checking_verify') && (
                      <Button
                        variant="outline"
                        size="sm"
                        className={isLocked
                          ? "text-slate-400 border-slate-200 cursor-not-allowed"
                          : "text-emerald-600 border-emerald-200 hover:bg-emerald-50"}
                        onClick={() => !isLocked && openVerifyDialog(entry)}
                        disabled={isLocked}
                        data-testid={`verify-${entry.id}`}
                      >
                        {isLocked ? (
                          <><Timer className="w-4 h-4 mr-1" />{cooldown}s</>
                        ) : (
                          <><CheckCircle className="w-4 h-4 mr-1" />Verify</>
                        )}
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Verify Dialog */}
      <Dialog open={verifyDialog} onOpenChange={setVerifyDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Verify Entry</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div className="p-4 bg-slate-50 rounded-xl">
              <p className="text-sm text-slate-500">Entry</p>
              <p className="font-semibold text-slate-800">{selectedEntry ? getEntryNumber(selectedEntry) : ''}</p>
              <p className="text-lg font-bold text-slate-800 mt-1">{selectedEntry ? formatCurrency(getEntryAmount(selectedEntry)) : ''}</p>
              {selectedEntry?.remarks && (
                <p className="text-xs text-slate-400 italic mt-1">Remarks: {selectedEntry.remarks}</p>
              )}
            </div>
            {selectedEntry && getCooldownRemaining(selectedEntry) > 0 && (
              <div className="flex items-center gap-2 p-3 bg-amber-50 border border-amber-200 rounded-lg text-sm text-amber-700" data-testid="cooldown-warning">
                <Timer className="w-4 h-4" />
                <span>Verification available in <strong>{getCooldownRemaining(selectedEntry)}</strong> seconds</span>
              </div>
            )}
            <div className="space-y-2">
              <label className="text-sm font-medium text-slate-700">Comment (Optional)</label>
              <Textarea value={comment} onChange={e => setComment(e.target.value)} placeholder="Add a verification note..." rows={3} data-testid="verify-comment" />
            </div>
          </div>
          <DialogFooter className="gap-2">
            <Button variant="outline" className="text-red-600 border-red-200 hover:bg-red-50"
              onClick={() => handleVerify('rejected')} disabled={verifying || (selectedEntry && getCooldownRemaining(selectedEntry) > 0)}
              data-testid="reject-btn">
              <XCircle className="w-4 h-4 mr-1" />Reject
            </Button>
            <Button className="bg-emerald-500 hover:bg-emerald-600 text-white"
              onClick={() => handleVerify('checked')} disabled={verifying || (selectedEntry && getCooldownRemaining(selectedEntry) > 0)}
              data-testid="approve-btn">
              <CheckCircle className="w-4 h-4 mr-1" />Approve
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
    </div>
    </div>
  );
};

export default CheckingPage;
