import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { expenseAPI, formatCurrency, formatDate } from '../services/api';
import { 
  Plus, Filter, Wallet, Eye, Edit, ChevronLeft, ChevronRight
} from 'lucide-react';
import { Button } from '../components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';

const EXPENSE_CATEGORIES = [
  'Fuel & Transport', 'Site Consumables', 'Office Supplies', 'Repairs & Maintenance',
  'Food & Refreshments', 'Utilities', 'Travel', 'Miscellaneous', 'Labour Charges',
  'Equipment Hire', 'Safety Equipment', 'Water Supply', 'Communication', 'Legal & Professional'
];

const ExpensesPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [expenses, setExpenses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ site_id: '', category: '', checked_status: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  useEffect(() => { loadExpenses(); }, [filters, pagination.page]);

  const loadExpenses = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit, ...filters };
      Object.keys(params).forEach(k => { if (!params[k]) delete params[k]; });
      const response = await expenseAPI.getExpenses(params);
      setExpenses(response.data.expenses || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch (error) {
      toast.error('Failed to load expenses');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-slide-in">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="expenses-title">Expenses</h1>
          <p className="text-slate-500 mt-1">Manage office and site expenses</p>
        </div>
        {hasPermission('expense_create') && (
          <Button onClick={() => navigate('/expenses/new')} className="btn-glossy-accent" data-testid="new-expense-btn">
            <Plus className="w-5 h-5 mr-2" />New Expense
          </Button>
        )}
      </div>

      <div className="glass-card p-4">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Select value={filters.site_id || "all"} onValueChange={(v) => setFilters({ ...filters, site_id: v === "all" ? "" : v })}>
            <SelectTrigger data-testid="filter-site"><SelectValue placeholder="All Sites" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sites</SelectItem>
              {sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
            </SelectContent>
          </Select>
          <Select value={filters.category || "all"} onValueChange={(v) => setFilters({ ...filters, category: v === "all" ? "" : v })}>
            <SelectTrigger data-testid="filter-category"><SelectValue placeholder="All Categories" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Categories</SelectItem>
              {EXPENSE_CATEGORIES.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}
            </SelectContent>
          </Select>
          <Select value={filters.checked_status || "all"} onValueChange={(v) => setFilters({ ...filters, checked_status: v === "all" ? "" : v })}>
            <SelectTrigger data-testid="filter-checked"><SelectValue placeholder="Check Status" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All</SelectItem>
              <SelectItem value="unchecked">Unchecked</SelectItem>
              <SelectItem value="checked">Checked</SelectItem>
            </SelectContent>
          </Select>
          <Button variant="outline" onClick={loadExpenses}><Filter className="w-4 h-4 mr-2" />Apply</Button>
        </div>
      </div>

      <div className="glass-card overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
          </div>
        ) : expenses.length === 0 ? (
          <div className="text-center py-16">
            <Wallet className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <p className="text-slate-500">No expenses found</p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full table-glossy">
                <thead>
                  <tr>
                    <th>Expense No</th>
                    <th>Date</th>
                    <th>Category</th>
                    <th>Site</th>
                    <th>Description</th>
                    <th>Mode</th>
                    <th>Amount</th>
                    <th>Check</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {expenses.map(exp => (
                    <tr key={exp.id} className={exp.checked_status === 'unchecked' ? 'unchecked-entry' : ''} data-testid={`expense-row-${exp.id}`}>
                      <td className="font-medium text-slate-800">{exp.expense_no}</td>
                      <td>{formatDate(exp.expense_date)}</td>
                      <td><span className="px-2 py-1 rounded-full text-xs font-medium bg-yellow-100 text-yellow-700">{exp.category}</span></td>
                      <td>{exp.site_name || '-'}</td>
                      <td className="max-w-48 truncate">{exp.description}</td>
                      <td>{exp.is_cash ? 'Cash' : 'Bank'}</td>
                      <td className="font-medium currency">{formatCurrency(exp.amount)}</td>
                      <td>
                        <span className={exp.checked_status === 'unchecked' ? 'unchecked-badge' : 'checked-badge'}>
                          {exp.checked_status}
                        </span>
                      </td>
                      <td>
                        {hasPermission('expense_create') && (
                          <Button size="sm" variant="ghost" onClick={() => navigate(`/expenses/${exp.id}/edit`)} data-testid={`edit-expense-${exp.id}`}><Edit className="w-4 h-4" /></Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {pagination.pages > 1 && (
              <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100">
                <p className="text-sm text-slate-500">
                  Showing {(pagination.page - 1) * pagination.limit + 1} to {Math.min(pagination.page * pagination.limit, pagination.total)} of {pagination.total}
                </p>
                <div className="flex items-center gap-2">
                  <Button size="sm" variant="outline" disabled={pagination.page === 1} onClick={() => setPagination(p => ({ ...p, page: p.page - 1 }))}><ChevronLeft className="w-4 h-4" /></Button>
                  <span className="text-sm text-slate-600">Page {pagination.page} of {pagination.pages}</span>
                  <Button size="sm" variant="outline" disabled={pagination.page === pagination.pages} onClick={() => setPagination(p => ({ ...p, page: p.page + 1 }))}><ChevronRight className="w-4 h-4" /></Button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default ExpensesPage;
