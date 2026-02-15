import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { checkingAPI, formatCurrency, formatDate } from '../services/api';
import { 
  CheckCircle, XCircle, AlertCircle, FileText, Receipt, 
  CreditCard, Wallet, Clock, MessageSquare, Filter
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Textarea } from '../components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '../components/ui/dialog';
import { toast } from 'sonner';

const CheckingPage = () => {
  const { hasPermission } = useAuth();
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [moduleFilter, setModuleFilter] = useState('');
  const [selectedEntry, setSelectedEntry] = useState(null);
  const [verifyDialog, setVerifyDialog] = useState(false);
  const [comment, setComment] = useState('');
  const [verifying, setVerifying] = useState(false);

  useEffect(() => {
    loadEntries();
  }, [moduleFilter]);

  const loadEntries = async () => {
    setLoading(true);
    try {
      const response = await checkingAPI.getPendingEntries(moduleFilter || undefined);
      setEntries(response.data.entries || []);
    } catch (error) {
      console.error('Failed to load entries:', error);
      toast.error('Failed to load pending entries');
    } finally {
      setLoading(false);
    }
  };

  const getModuleIcon = (module) => {
    switch (module) {
      case 'challans': return FileText;
      case 'bills': return Receipt;
      case 'payments': return CreditCard;
      case 'expenses': return Wallet;
      default: return Clock;
    }
  };

  const getModuleColor = (module) => {
    switch (module) {
      case 'challans': return 'bg-sky-100 text-sky-700';
      case 'bills': return 'bg-pink-100 text-pink-700';
      case 'payments': return 'bg-emerald-100 text-emerald-700';
      case 'expenses': return 'bg-yellow-100 text-yellow-700';
      default: return 'bg-slate-100 text-slate-700';
    }
  };

  const handleVerify = async (status) => {
    if (!selectedEntry) return;
    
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
      const message = error.response?.data?.detail || 'Failed to verify entry';
      toast.error(message);
    } finally {
      setVerifying(false);
    }
  };

  const openVerifyDialog = (entry) => {
    setSelectedEntry(entry);
    setComment('');
    setVerifyDialog(true);
  };

  const getEntryNumber = (entry) => {
    return entry.challan_no || entry.bill_no || entry.payment_no || entry.expense_no || entry.receipt_no || '-';
  };

  const getEntryAmount = (entry) => {
    return entry.total_amount || entry.amount || entry.net_amount || 0;
  };

  return (
    <div className="space-y-6 animate-slide-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Checking Dashboard</h1>
          <p className="text-slate-500 mt-1">Verify and approve pending entries</p>
        </div>
        <div className="flex items-center gap-2">
          <AlertCircle className="w-5 h-5 text-red-500" />
          <span className="text-lg font-semibold text-slate-800">
            {entries.length} Unchecked
          </span>
        </div>
      </div>

      {/* Filters */}
      <div className="glass-card p-4">
        <div className="flex flex-col md:flex-row md:items-center gap-4">
          <Select 
            value={moduleFilter || "all"} 
            onValueChange={(value) => setModuleFilter(value === "all" ? "" : value)}
          >
            <SelectTrigger className="w-48" data-testid="filter-module">
              <SelectValue placeholder="All Modules" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Modules</SelectItem>
              <SelectItem value="challans">Challans</SelectItem>
              <SelectItem value="bills">Bills</SelectItem>
              <SelectItem value="payments">Payments</SelectItem>
              <SelectItem value="expenses">Expenses</SelectItem>
              <SelectItem value="govt_receipts">Receipts</SelectItem>
            </SelectContent>
          </Select>
          <Button variant="outline" onClick={loadEntries}>
            <Filter className="w-4 h-4 mr-2" />
            Refresh
          </Button>
        </div>
      </div>

      {/* Entries List */}
      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
        </div>
      ) : entries.length === 0 ? (
        <div className="glass-card p-16 text-center">
          <CheckCircle className="w-20 h-20 mx-auto text-emerald-400 mb-4" />
          <h2 className="text-xl font-bold text-slate-800 mb-2">All Caught Up!</h2>
          <p className="text-slate-500">No unchecked entries pending verification.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {entries.map(entry => {
            const Icon = getModuleIcon(entry._module);
            return (
              <div 
                key={`${entry._module}-${entry.id}`}
                className="glass-card p-4 border-l-4 border-red-500 bg-red-50/30 hover:shadow-lg transition-all"
                data-testid={`entry-${entry.id}`}
              >
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div className="flex items-start gap-4">
                    <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${getModuleColor(entry._module)}`}>
                      <Icon className="w-6 h-6" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className={`px-2 py-0.5 rounded text-xs font-medium uppercase ${getModuleColor(entry._module)}`}>
                          {entry._module.replace('_', ' ')}
                        </span>
                        <span className="unchecked-badge">Unchecked</span>
                      </div>
                      <h3 className="font-semibold text-slate-800 mt-1">{getEntryNumber(entry)}</h3>
                      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-1 text-sm text-slate-500">
                        <span>{formatDate(entry.created_at)}</span>
                        {entry.site_name && <span>• {entry.site_name}</span>}
                        {entry.party_name && <span>• {entry.party_name}</span>}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-4 ml-16 md:ml-0">
                    <div className="text-right">
                      <p className="text-2xl font-bold text-slate-800">
                        {formatCurrency(getEntryAmount(entry))}
                      </p>
                    </div>
                    
                    {hasPermission('checking_verify') && (
                      <div className="flex items-center gap-2">
                        <Button
                          variant="outline"
                          className="text-emerald-600 border-emerald-200 hover:bg-emerald-50"
                          onClick={() => openVerifyDialog(entry)}
                          data-testid={`verify-${entry.id}`}
                        >
                          <CheckCircle className="w-4 h-4 mr-2" />
                          Verify
                        </Button>
                      </div>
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
              <p className="text-lg font-bold text-slate-800 mt-1">
                {selectedEntry ? formatCurrency(getEntryAmount(selectedEntry)) : ''}
              </p>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium text-slate-700">Comment (Optional)</label>
              <Textarea
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder="Add a verification note..."
                rows={3}
                data-testid="verify-comment"
              />
            </div>
          </div>
          <DialogFooter className="gap-2">
            <Button
              variant="outline"
              className="text-red-600 border-red-200 hover:bg-red-50"
              onClick={() => handleVerify('rejected')}
              disabled={verifying}
              data-testid="reject-btn"
            >
              <XCircle className="w-4 h-4 mr-2" />
              Reject
            </Button>
            <Button
              className="bg-emerald-500 hover:bg-emerald-600 text-white"
              onClick={() => handleVerify('checked')}
              disabled={verifying}
              data-testid="approve-btn"
            >
              <CheckCircle className="w-4 h-4 mr-2" />
              Approve
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default CheckingPage;
