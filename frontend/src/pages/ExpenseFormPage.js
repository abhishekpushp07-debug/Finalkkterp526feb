import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { toast } from 'sonner';
import { expenseAPI } from '../services/api';
import { Button } from '../components/ui/button';
import { DailyKharchForm } from '../components/expenses/DailyKharchForm';
import { LegacyExpenseForm } from '../components/expenses/LegacyExpenseForm';

// New Daily Kharch always comes from a wallet; an old (pre-wallet) expense still opens in its old form.
const ExpenseFormPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [expense, setExpense] = useState(null);
  const [loading, setLoading] = useState(Boolean(id));

  useEffect(() => {
    if (!id) return;
    expenseAPI.getExpense(id).then(r => setExpense(r.data.expense))
      .catch(() => { toast.error('Daily Kharch load nahi hui'); navigate('/expenses'); })
      .finally(() => setLoading(false));
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (loading) return <div className="flex justify-center py-20"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>;
  const legacy = Boolean(expense) && !expense.wallet_kharch && !expense.reverses_expense_id;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#fff7ed 0%,#fed7aa 50%,#f8fafc 100%)' }} data-testid="expense-form-page">
      <div className="max-w-5xl mx-auto px-4 py-6 space-y-6">
        <div className="flex items-center gap-4">
          <Button variant="ghost" onClick={() => navigate(id ? `/expenses/${id}` : '/expenses')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
          <div>
            <h1 className="text-2xl font-bold text-slate-800" data-testid="expense-form-title">{id ? `${expense?.expense_no || ''} badliye` : 'Nayi Daily Kharch'}</h1>
            <p className="text-slate-500">{legacy ? 'Purana expense — jaise save hua tha' : 'Staff ya site ke wallet se diya gaya kharch'}</p>
          </div>
        </div>
        {legacy ? <LegacyExpenseForm expense={expense} /> : <DailyKharchForm expense={id ? expense : null} />}
      </div>
    </div>
  );
};

export default ExpenseFormPage;
