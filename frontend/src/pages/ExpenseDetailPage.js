import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { expenseAPI, formatCurrency, formatDate } from '../services/api';
import { ArrowLeft, Edit, MapPin, User, Calendar, Landmark, Banknote, Loader2, Tag } from 'lucide-react';
import { Button } from '../components/ui/button';
import { CashWalletCard } from '../components/wallet/CashWalletCard';
import { toast } from 'sonner';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { ReverseKharchDialog, ReverseButton } from '../components/wallet/ReverseKharchDialog';
import { CheckStatusBadge, RejectedNote } from '../components/checking/CheckStatusBadge';
import { CheckHere } from '../components/checking/CheckHere';
import { goBack } from '../hooks/useListState';

const ExpenseDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const [expense, setExpense] = useState(null);
  const [loading, setLoading] = useState(true);
  const [reversing, setReversing] = useState(false);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadExpense(); }, [id]);

  const loadExpense = async () => {
    try {
      const res = await expenseAPI.getExpense(id);
      setExpense(res.data.expense);
    } catch { 
      toast.error('Failed to load expense'); 
      navigate('/expenses'); 
    }
    finally { setLoading(false); }
  };

  const getCategoryBadge = (category) => {
    const colors = {
      fuel: 'bg-red-100 text-red-700',
      travel: 'bg-blue-100 text-blue-700',
      site_welfare: 'bg-emerald-100 text-emerald-700',
      repairs: 'bg-orange-100 text-orange-700',
      electricity: 'bg-yellow-100 text-yellow-700',
      telephone: 'bg-purple-100 text-purple-700',
      stationery: 'bg-pink-100 text-pink-700',
      rent: 'bg-indigo-100 text-indigo-700',
      insurance: 'bg-teal-100 text-teal-700',
      legal: 'bg-slate-100 text-slate-700',
      petty_cash: 'bg-amber-100 text-amber-700',
      medical: 'bg-rose-100 text-rose-700',
      refreshments: 'bg-lime-100 text-lime-700',
      miscellaneous: 'bg-gray-100 text-gray-700'
    };
    return colors[category] || 'bg-slate-100 text-slate-700';
  };

  const formatCategory = (cat) => {
    return (cat || '').split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
  };

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <Loader2 className="w-8 h-8 animate-spin text-sky-500" />
      </div>
    );
  }

  if (!expense) return null;
  const reversed = Boolean(expense.reversal_id), isReversal = Boolean(expense.reverses_expense_id);
  const canReverse = expense.wallet_kharch && expense.amount > 0 && !reversed && !isReversal && expense.checked_status !== 'rejected' && hasPermission('finance.expense.edit');

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#fff7ed 0%,#fed7aa 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6">
      {/* Header */}
      <div className="flex items-center justify-between page-header">
        <div className="flex items-center gap-4">
          <Button variant="ghost" onClick={() => goBack(navigate, '/expenses')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
          <div>
            <h1 className="text-2xl font-bold text-slate-800" data-testid="expense-no">
              {expense.expense_no}
            </h1>
            <div className="flex items-center gap-3 mt-1">
              <span className={`px-3 py-1 rounded-full text-xs font-medium ${getCategoryBadge(expense.category)}`}>
                {formatCategory(expense.category)}
              </span>
              <CheckHere module="expenses" entry={expense} testId="expense-check-status" onDone={loadExpense}><CheckStatusBadge status={expense.checked_status} testId="expense-check-status" /></CheckHere>
              {reversed && <span className="px-3 py-1 rounded-full text-xs font-semibold bg-red-100 text-red-700" data-testid="expense-reversed-badge">Reversed {formatDate(expense.reversal_date)}</span>}
              {isReversal && <button type="button" onClick={() => navigate(`/expenses/${expense.reverses_expense_id}`)} className="px-3 py-1 rounded-full text-xs font-semibold bg-teal-100 text-teal-800 hover:bg-teal-200" data-testid="expense-reversal-of">Reverse entry · asli entry dekhiye</button>}
            </div>
            <RejectedNote status={expense.checked_status} testId="expense-rejected-note" />
          </div>
        </div>
        <div className="flex items-center gap-2">
          {canReverse && <ReverseButton onClick={() => setReversing(true)} testId="reverse-expense-btn" />}
          {hasPermission('expense_edit') && !reversed && !isReversal && (
            <Button variant="outline" onClick={() => navigate(`/expenses/${id}/edit`)} data-testid="edit-expense-btn">
              <Edit className="w-4 h-4 mr-2" />Edit
            </Button>
          )}
        </div>
      </div>

      {/* Amount Hero */}
      <div className="glass-card p-6 bg-gradient-to-r from-rose-50 to-pink-50">
        <div className="flex items-center justify-between hero-row">
          <div>
            <p className="text-sm text-slate-500 mb-1">Expense Amount</p>
            <p className="text-4xl font-bold text-rose-600 hero-amount" data-testid="expense-amount">
              {formatCurrency(expense.amount)}
            </p>
          </div>
          <div className="flex items-center gap-2">
            {expense.is_cash ? (
              <div className="flex items-center gap-2 px-4 py-2 bg-amber-100 rounded-lg">
                <Banknote className="w-5 h-5 text-amber-600" />
                <span className="font-medium text-amber-700">Cash</span>
              </div>
            ) : (
              <div className="flex items-center gap-2 px-4 py-2 bg-sky-100 rounded-lg">
                <Landmark className="w-5 h-5 text-sky-600" />
                <span className="font-medium text-sky-700">Bank</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 text-slate-500 text-sm mb-1">
            <Calendar className="w-4 h-4" />Date
          </div>
          <p className="font-semibold text-slate-800">{formatDate(expense.expense_date)}</p>
        </div>
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 text-slate-500 text-sm mb-1">
            <MapPin className="w-4 h-4" />Site
          </div>
          <p className="font-semibold text-slate-800">{expense.site_name || '-'}</p>
        </div>
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 text-slate-500 text-sm mb-1">
            <Tag className="w-4 h-4" />Category
          </div>
          <p className="font-semibold text-slate-800">{formatCategory(expense.category)}</p>
        </div>
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 text-slate-500 text-sm mb-1">
            <User className="w-4 h-4" />Paid To
          </div>
          <p className="font-semibold text-slate-800" data-testid="expense-paid-to">{expense.paid_to || expense.party_name || '-'}</p>
        </div>
      </div>


      <ReverseKharchDialog kind="daily" entry={reversing ? expense : null} onClose={() => setReversing(false)} onDone={() => { setReversing(false); loadExpense(); }} />

      {/* Bank Details */}
      {expense.is_cash && <CashWalletCard source={expense} testId="expense-cash-wallet" />}
      {!expense.is_cash && expense.bank_name && (
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 mb-2">
            <Landmark className="w-5 h-5 text-sky-500" />
            <h3 className="font-semibold text-slate-800">Bank Details</h3>
          </div>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-slate-500">Bank:</span>
              <span className="ml-2 font-medium text-slate-800">{expense.bank_name}</span>
            </div>
            {expense.cheque_no && (
              <div>
                <span className="text-slate-500">Cheque/Ref:</span>
                <span className="ml-2 font-medium text-slate-800">{expense.cheque_no}</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Description */}
      {expense.description && (
        <div className="glass-card p-6">
          <h3 className="text-sm font-semibold text-slate-500 uppercase mb-2">Description</h3>
          <p className="text-slate-700">{expense.description}</p>
        </div>
      )}

      {/* Remarks */}
      {expense.remarks && (
        <div className="glass-card p-6">
          <h3 className="text-sm font-semibold text-slate-500 uppercase mb-2">Remarks</h3>
          <p className="text-slate-700">{expense.remarks}</p>
        </div>
      )}

      {/* Attachments */}
      <EntryDocuments module="expenses" entityId={id} onChange={loadExpense} />

      {/* Meta Info */}
      <div className="glass-card p-4 text-sm text-slate-500">
        <p>Created: {formatDate(expense.created_at)} {expense.created_by_name && `by ${expense.created_by_name}`}</p>
        {expense.checked_by_name && <p>Checked by: {expense.checked_by_name} on {formatDate(expense.checked_at)}</p>}
      </div>
      </div>
    </div>
  );
};

export default ExpenseDetailPage;
