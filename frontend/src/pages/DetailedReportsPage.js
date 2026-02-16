import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import {
  FileText, Receipt, CreditCard, Wallet, TrendingUp, Package,
  ArrowLeft, ChevronRight, ChevronDown, Loader2, Filter, ChevronLeft
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const REPORT_META = {
  challans: { icon: FileText, color: 'from-blue-500 to-blue-700', border: 'border-l-blue-500', bg: 'bg-blue-50' },
  bills: { icon: Receipt, color: 'from-rose-500 to-rose-700', border: 'border-l-rose-500', bg: 'bg-rose-50' },
  payments: { icon: CreditCard, color: 'from-emerald-500 to-emerald-700', border: 'border-l-emerald-500', bg: 'bg-emerald-50' },
  expenses: { icon: Wallet, color: 'from-amber-500 to-amber-700', border: 'border-l-amber-500', bg: 'bg-amber-50' },
  receipts: { icon: TrendingUp, color: 'from-violet-500 to-violet-700', border: 'border-l-violet-500', bg: 'bg-violet-50' },
  'inventory-transactions': { icon: Package, color: 'from-teal-500 to-teal-700', border: 'border-l-teal-500', bg: 'bg-teal-50' },
};

const SKIP_KEYS = new Set(['id', 'company_id', 'project_id', 'site_id', 'party_id', 'created_by', 'updated_by', 'checked_by', 'bank_account_id', 'source_challan_id', 'transfer_id', 'attachments', 'line_items', 'items', 'bill_references']);
const MONEY_KEYS = new Set(['amount', 'total_amount', 'grand_total', 'subtotal', 'discount_amount', 'transport_charge', 'labour_charge', 'other_charge', 'gst_amount', 'tax_amount', 'rate', 'last_rate', 'net_amount', 'gross_amount', 'tds_deduction', 'gst_deduction', 'retention_deduction', 'other_deduction', 'value']);

const Field = ({ label, value }) => {
  if (value === null || value === undefined || value === '') return null;
  const isMoney = MONEY_KEYS.has(label);
  const displayVal = isMoney && typeof value === 'number' ? formatCurrency(value) : typeof value === 'boolean' ? (value ? 'Yes' : 'No') : String(value);
  return (
    <div className="py-1.5">
      <span className="text-xs text-slate-500 uppercase tracking-wide">{label.replace(/_/g, ' ')}</span>
      <p className={`text-sm font-semibold ${isMoney ? 'text-slate-900' : 'text-slate-700'}`}>{displayVal}</p>
    </div>
  );
};

const TransactionCard = ({ card, reportId }) => {
  const [expanded, setExpanded] = useState(false);
  const meta = REPORT_META[reportId] || REPORT_META.challans;
  const fields = Object.entries(card).filter(([k]) => !SKIP_KEYS.has(k));
  const mainFields = fields.filter(([k]) => !Array.isArray(card[k]) && typeof card[k] !== 'object');
  const lineItems = card.line_items || card.items || [];

  // Primary info
  const refNo = card.challan_no || card.bill_no || card.payment_no || card.expense_no || card.receipt_no || card.txn_no || '';
  const date = card.challan_date || card.bill_date || card.payment_date || card.expense_date || card.receipt_date || card.txn_date || '';
  const amount = card.grand_total || card.total_amount || card.amount || card.net_amount || 0;

  return (
    <div className={`bg-white rounded-xl border-l-4 ${meta.border} border border-slate-200 shadow-sm hover:shadow-md transition-shadow`} data-testid={`detail-card-${refNo}`}>
      {/* Card Header */}
      <button onClick={() => setExpanded(!expanded)} className="w-full p-4 text-left">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${meta.color} flex items-center justify-center`}>
              <meta.icon className="w-5 h-5 text-white" />
            </div>
            <div>
              <p className="font-bold text-slate-900">{refNo}</p>
              <p className="text-xs text-slate-500">{date} {card.site_name ? `· ${card.site_name}` : ''} {card.party_name ? `· ${card.party_name}` : ''}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="text-right">
              <p className="text-lg font-black text-slate-900">{typeof amount === 'number' ? formatCurrency(amount) : amount}</p>
              <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${card.checked_status === 'checked' ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'}`}>
                {card.checked_status || 'unchecked'}
              </span>
            </div>
            {expanded ? <ChevronDown className="w-5 h-5 text-slate-400" /> : <ChevronRight className="w-5 h-5 text-slate-400" />}
          </div>
        </div>
      </button>

      {/* Expanded Details */}
      {expanded && (
        <div className="px-4 pb-4 border-t border-slate-100">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-x-4 gap-y-1 mt-3">
            {mainFields.map(([k, v]) => <Field key={k} label={k} value={v} />)}
          </div>

          {/* Line Items */}
          {lineItems.length > 0 && (
            <div className="mt-4">
              <p className="text-xs font-bold text-slate-600 uppercase tracking-wide mb-2">Line Items ({lineItems.length})</p>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-slate-200">
                      {Object.keys(lineItems[0]).filter(k => !k.startsWith('_') && k !== 'item_id').map(k => (
                        <th key={k} className="text-left py-1.5 px-2 font-semibold text-slate-500 uppercase">{k.replace(/_/g, ' ')}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {lineItems.map((li, i) => (
                      <tr key={i} className="border-b border-slate-50">
                        {Object.entries(li).filter(([k]) => !k.startsWith('_') && k !== 'item_id').map(([k, v]) => (
                          <td key={k} className="py-1.5 px-2 text-slate-700">
                            {typeof v === 'number' && MONEY_KEYS.has(k) ? formatCurrency(v) : String(v ?? '')}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const DetailedReportsPage = () => {
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [activeReport, setActiveReport] = useState(null);
  const [cards, setCards] = useState([]);
  const [loading, setLoading] = useState(false);
  const [pagination, setPagination] = useState({ page: 1, total: 0, pages: 0 });
  const [filters, setFilters] = useState({ sites: '', parties: '', checked: 'all', date_from: '', date_to: '' });
  const [parties, setParties] = useState([]);

  useEffect(() => {
    api.get('/api/detailed-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed to load'));
    api.get('/api/parties').then(r => setParties(r.data?.parties || [])).catch(() => {});
  }, []);

  const loadCards = useCallback(async (rpt, page = 1) => {
    if (!rpt) return;
    setLoading(true);
    try {
      const params = { page, limit: 20 };
      if (filters.sites) params.sites = filters.sites;
      if (filters.parties) params.parties = filters.parties;
      if (filters.checked !== 'all') params.checked = filters.checked;
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      const res = await api.get(`/api/detailed-reports${rpt.endpoint}`, { params });
      setCards(res.data.cards || []);
      setPagination({ page: res.data.page, total: res.data.total, pages: res.data.pages });
    } catch { toast.error('Failed to load'); }
    finally { setLoading(false); }
  }, [filters]);

  const selectReport = (rpt) => { setActiveReport(rpt); loadCards(rpt); };
  const goBack = () => { setActiveReport(null); setCards([]); };

  if (!catalog) return <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>;

  if (activeReport) {
    const meta = REPORT_META[activeReport.id] || REPORT_META.challans;
    const Icon = meta.icon;
    return (
      <div className="space-y-4" data-testid="detailed-report-view">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={goBack} className="p-1.5 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
            <div className={`p-2 rounded-lg bg-gradient-to-br ${meta.color}`}><Icon className="w-5 h-5 text-white" /></div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">{activeReport.name}</h1>
              <p className="text-xs text-slate-500">{activeReport.description} · {pagination.total} transactions</p>
            </div>
          </div>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap gap-3 items-end bg-white border rounded-lg p-3" data-testid="detailed-filters">
          <div><Label className="text-xs">Site</Label>
            <Select value={filters.sites || 'all'} onValueChange={v => setFilters(f => ({ ...f, sites: v === 'all' ? '' : v }))}>
              <SelectTrigger className="h-9 w-44"><SelectValue placeholder="All Sites" /></SelectTrigger>
              <SelectContent><SelectItem value="all">All Sites</SelectItem>{(sites||[]).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          <div><Label className="text-xs">Party</Label>
            <Select value={filters.parties || 'all'} onValueChange={v => setFilters(f => ({ ...f, parties: v === 'all' ? '' : v }))}>
              <SelectTrigger className="h-9 w-44"><SelectValue placeholder="All Parties" /></SelectTrigger>
              <SelectContent><SelectItem value="all">All Parties</SelectItem>{parties.map(p => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          <div><Label className="text-xs">Status</Label>
            <Select value={filters.checked} onValueChange={v => setFilters(f => ({ ...f, checked: v }))}>
              <SelectTrigger className="h-9 w-32"><SelectValue /></SelectTrigger>
              <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="checked">Checked</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem></SelectContent>
            </Select>
          </div>
          <div><Label className="text-xs">From</Label><Input type="date" className="h-9 w-36" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>
          <div><Label className="text-xs">To</Label><Input type="date" className="h-9 w-36" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>
          <Button size="sm" className="h-9" onClick={() => loadCards(activeReport)} data-testid="apply-filters-btn"><Filter className="w-4 h-4 mr-1" />Apply</Button>
        </div>

        {/* Advanced Filters */}
        <AdvancedFilters
          filters={filters}
          onChange={(k, v) => setFilters(f => ({ ...f, [k]: v }))}
          onApply={() => loadCards(activeReport)}
          config={[
            { key: 'amount_min', label: 'Amount Min', type: 'number', placeholder: 'Min' },
            { key: 'amount_max', label: 'Amount Max', type: 'number', placeholder: 'Max' },
            { key: 'keyword', label: 'Keyword / Ref', type: 'text', placeholder: 'Search remarks, ref...' },
            { key: 'payment_mode', label: 'Payment Mode', type: 'select', options: [{value:'cash',label:'Cash'},{value:'bank',label:'Bank'},{value:'upi',label:'UPI'}] },
          ]}
        />

        {/* Cards */}
        {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div> : (
          <div className="space-y-3">
            {cards.length === 0 ? (
              <div className="text-center py-16 text-slate-400"><FileText className="w-10 h-10 mx-auto mb-2 opacity-50" /><p>No transactions found</p></div>
            ) : cards.map((card, i) => (
              <TransactionCard key={card.id || i} card={card} reportId={activeReport.id} />
            ))}
          </div>
        )}

        {/* Pagination */}
        {pagination.pages > 1 && (
          <div className="flex items-center justify-center gap-4 py-4">
            <Button size="sm" variant="outline" disabled={pagination.page <= 1} onClick={() => loadCards(activeReport, pagination.page - 1)}><ChevronLeft className="w-4 h-4" /></Button>
            <span className="text-sm text-slate-600">Page {pagination.page} of {pagination.pages}</span>
            <Button size="sm" variant="outline" disabled={pagination.page >= pagination.pages} onClick={() => loadCards(activeReport, pagination.page + 1)}><ChevronRight className="w-4 h-4" /></Button>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="detailed-reports-home">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Detailed Transaction Reports</h1>
        <p className="text-sm text-slate-500 mt-1">Full transaction card view — every field, every detail</p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {catalog.reports.map(rpt => {
          const meta = REPORT_META[rpt.id] || REPORT_META.challans;
          const Icon = meta.icon;
          return (
            <button key={rpt.id} onClick={() => selectReport(rpt)} className={`text-left p-5 rounded-xl border ${meta.bg} border-slate-200 hover:shadow-lg transition-all group`} data-testid={`detailed-card-${rpt.id}`}>
              <div className="flex items-center gap-3 mb-3">
                <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${meta.color} flex items-center justify-center`}><Icon className="w-5 h-5 text-white" /></div>
                <ChevronRight className="w-4 h-4 text-slate-400 ml-auto group-hover:translate-x-1 transition-transform" />
              </div>
              <h3 className="font-bold text-slate-800">{rpt.name}</h3>
              <p className="text-xs text-slate-500 mt-1">{rpt.description}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
};

export default DetailedReportsPage;
