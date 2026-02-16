import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { ledgerAPI, formatCurrency, formatDate } from '../services/api';
import { 
  BookOpen, Search, ArrowUpRight, ArrowDownRight, Filter, Loader2,
  Download, FileSpreadsheet, FileText
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const LedgersPage = () => {
  const { sites } = useSite();
  const [parties, setParties] = useState([]);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const [partyType, setPartyType] = useState('supplier');
  const [selectedPartyId, setSelectedPartyId] = useState('');
  const [search, setSearch] = useState('');
  const [ledger, setLedger] = useState(null);
  const [loading, setLoading] = useState(false);
  const [partyLoading, setPartyLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [dateRange, setDateRange] = useState({ from: '', to: '' });
  const [selectedSiteIds, setSelectedSiteIds] = useState([]);

  // Server-side party search
  const searchParties = useCallback(async (query, type) => {
    setPartyLoading(true);
    try {
      const params = { party_type: type, limit: 50 };
      if (query) params.search = query;
      const res = await api.get('/api/masters/smart/parties', { params });
      setParties(res.data?.parties || []);
    } catch { toast.error('Failed to load parties'); }
    finally { setPartyLoading(false); }
  }, []);

  useEffect(() => { searchParties('', partyType); }, [partyType]);

  // Debounced search
  useEffect(() => {
    const t = setTimeout(() => searchParties(search, partyType), 200);
    return () => clearTimeout(t);
  }, [search, partyType]);

  const getFilterParams = useCallback(() => {
    const params = {};
    if (dateRange.from) params.from_date = dateRange.from;
    if (dateRange.to) params.to_date = dateRange.to;
    if (selectedSiteIds.length > 0) params.site_ids = selectedSiteIds.join(',');
    return params;
  }, [dateRange, selectedSiteIds]);

  const loadLedger = async (partyId) => {
    if (!partyId) return;
    setLoading(true);
    setSelectedPartyId(partyId);
    try {
      const res = await ledgerAPI.getPartyLedger(partyId, getFilterParams());
      setLedger(res.data);
    } catch {
      toast.error('Failed to load ledger');
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (fmt) => {
    if (!selectedPartyId) return;
    setExporting(true);
    try {
      const params = getFilterParams();
      const res = fmt === 'excel'
        ? await ledgerAPI.exportExcel(selectedPartyId, params)
        : await ledgerAPI.exportPdf(selectedPartyId, params);
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `Ledger_${ledger?.party?.name?.replace(/\s+/g, '_') || 'export'}.${fmt === 'excel' ? 'xlsx' : 'pdf'}`;
      a.click();
      window.URL.revokeObjectURL(url);
      toast.success(`Exported as ${fmt.toUpperCase()}`);
    } catch { toast.error('Export failed'); }
    finally { setExporting(false); }
  };

  const toggleSite = (siteId) => {
    setSelectedSiteIds(prev =>
      prev.includes(siteId) ? prev.filter(s => s !== siteId) : [...prev, siteId]
    );
  };

  return (
    <div className="space-y-6 animate-slide-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-800" data-testid="ledgers-title">Ledgers</h1>
        <p className="text-slate-500 mt-1">View party-wise transaction ledgers</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Party Selection Panel */}
        <div className="lg:col-span-1 space-y-4">
          <div className="glass-card p-4 space-y-4">
            <Select value={partyType} onValueChange={(v) => { setPartyType(v); setLedger(null); setSelectedPartyId(''); }}>
              <SelectTrigger data-testid="ledger-party-type"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="supplier">Suppliers</SelectItem>
                <SelectItem value="subcontractor">Subcontractors</SelectItem>
                <SelectItem value="labour_contractor">Labour Contractors</SelectItem>
                <SelectItem value="staff">Staff</SelectItem>
                <SelectItem value="lender">Lenders</SelectItem>
              </SelectContent>
            </Select>

            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search party..." className="pl-10" data-testid="ledger-search" />
            </div>

            {/* Site Multi-Select Filter */}
            <div>
              <p className="text-xs font-medium text-slate-500 mb-2">Filter by Site</p>
              <div className="max-h-32 overflow-y-auto space-y-1 border border-slate-200 rounded-lg p-2" data-testid="site-filter">
                <button
                  onClick={() => setSelectedSiteIds([])}
                  className={`w-full text-left px-2 py-1.5 rounded text-xs font-medium transition-colors ${selectedSiteIds.length === 0 ? 'bg-sky-100 text-sky-700' : 'hover:bg-slate-50 text-slate-600'}`}
                  data-testid="site-filter-all"
                >
                  All Sites
                </button>
                {(sites || []).map(s => (
                  <button
                    key={s.id}
                    onClick={() => toggleSite(s.id)}
                    className={`w-full text-left px-2 py-1.5 rounded text-xs transition-colors ${selectedSiteIds.includes(s.id) ? 'bg-sky-100 text-sky-700 font-medium' : 'hover:bg-slate-50 text-slate-600'}`}
                    data-testid={`site-filter-${s.id}`}
                  >
                    {s.name}
                  </button>
                ))}
              </div>
              {selectedSiteIds.length > 0 && (
                <p className="text-xs text-sky-600 mt-1">{selectedSiteIds.length} site(s) selected</p>
              )}
            </div>

            <div className="space-y-1 max-h-96 overflow-y-auto">
              {partyLoading ? (
                <div className="flex justify-center py-4"><Loader2 className="w-5 h-5 animate-spin text-slate-400" /></div>
              ) : parties.map(p => (
                <button
                  key={p.id}
                  onClick={() => loadLedger(p.id)}
                  className={`w-full text-left px-3 py-2.5 rounded-lg text-sm transition-all ${
                    selectedPartyId === p.id 
                      ? 'bg-sky-100 text-sky-700 font-medium' 
                      : 'hover:bg-slate-50 text-slate-700'
                  }`}
                  data-testid={`party-${p.id}`}
                >
                  {p.name}
                  {p.code && <span className="text-xs text-slate-400 ml-2">{p.code}</span>}
                </button>
              ))}
              {!partyLoading && parties.length === 0 && (
                <p className="text-center text-sm text-slate-400 py-4">No parties found</p>
              )}
            </div>
          </div>
        </div>

        {/* Ledger View */}
        <div className="lg:col-span-3">
          {!ledger && !loading && (
            <div className="glass-card p-16 text-center">
              <BookOpen className="w-20 h-20 mx-auto text-slate-300 mb-4" />
              <h2 className="text-xl font-bold text-slate-800 mb-2">Select a Party</h2>
              <p className="text-slate-500">Choose a party from the left to view their ledger</p>
            </div>
          )}

          {loading && (
            <div className="glass-card p-16 flex items-center justify-center">
              <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
            </div>
          )}

          {ledger && !loading && (
            <div className="space-y-4">
              {/* Party Header + Filters + Export */}
              <div className="glass-card p-6">
                <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                  <div>
                    <h2 className="text-xl font-bold text-slate-800" data-testid="ledger-party-name">{ledger.party.name}</h2>
                    <span className="text-sm text-slate-500 capitalize">{ledger.party.party_type.replace('_', ' ')}</span>
                    {selectedSiteIds.length > 0 && (
                      <p className="text-xs text-sky-600 mt-1">{selectedSiteIds.length} site(s) filtered</p>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Input type="date" value={dateRange.from} onChange={(e) => setDateRange(prev => ({ ...prev, from: e.target.value }))} className="w-36 h-9" placeholder="From" data-testid="ledger-date-from" />
                    <Input type="date" value={dateRange.to} onChange={(e) => setDateRange(prev => ({ ...prev, to: e.target.value }))} className="w-36 h-9" placeholder="To" data-testid="ledger-date-to" />
                    <Button variant="outline" size="sm" onClick={() => loadLedger(selectedPartyId)} data-testid="apply-ledger-filter"><Filter className="w-4 h-4" /></Button>
                    <div className="h-6 w-px bg-slate-200" />
                    <Button variant="outline" size="sm" onClick={() => handleExport('excel')} disabled={exporting} data-testid="export-excel-btn">
                      <FileSpreadsheet className="w-4 h-4 mr-1" />Excel
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => handleExport('pdf')} disabled={exporting} data-testid="export-pdf-btn">
                      <FileText className="w-4 h-4 mr-1" />PDF
                    </Button>
                  </div>
                </div>
              </div>

              {/* Advanced Filters for Ledger */}
              <AdvancedFilters
                filters={dateRange}
                onChange={(k, v) => setDateRange(prev => ({ ...prev, [k]: v }))}
                onApply={() => loadLedger(selectedPartyId)}
                config={[
                  { key: 'amount_min', label: 'Amount Min', type: 'number', placeholder: 'Min' },
                  { key: 'amount_max', label: 'Amount Max', type: 'number', placeholder: 'Max' },
                  { key: 'type_filter', label: 'Type', type: 'select', options: [{value:'bill',label:'Bills Only'},{value:'payment',label:'Payments Only'}] },
                ]}
              />

              {/* Summary Cards */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="glass-card p-4 text-center">
                  <p className="text-xs text-slate-500 uppercase tracking-wider">Opening</p>
                  <p className="text-lg font-bold text-slate-800 mt-1">{formatCurrency(Math.abs(ledger.summary.opening_balance))}</p>
                  <span className="text-xs text-slate-500">{ledger.summary.opening_balance >= 0 ? 'Dr' : 'Cr'}</span>
                </div>
                <div className="glass-card p-4 text-center">
                  <p className="text-xs text-slate-500 uppercase tracking-wider">Total Bills</p>
                  <p className="text-lg font-bold text-red-600 mt-1">{formatCurrency(ledger.summary.total_debit)}</p>
                </div>
                <div className="glass-card p-4 text-center">
                  <p className="text-xs text-slate-500 uppercase tracking-wider">Total Paid</p>
                  <p className="text-lg font-bold text-emerald-600 mt-1">{formatCurrency(ledger.summary.total_credit)}</p>
                </div>
                <div className="glass-card p-4 text-center border-2 border-sky-200">
                  <p className="text-xs text-slate-500 uppercase tracking-wider">Closing</p>
                  <p className="text-lg font-bold text-sky-700 mt-1" data-testid="closing-balance">{formatCurrency(Math.abs(ledger.summary.closing_balance))}</p>
                  <span className="text-xs text-slate-500">{ledger.summary.closing_balance >= 0 ? 'Dr (We Owe)' : 'Cr (They Owe)'}</span>
                </div>
              </div>

              {/* Transaction Table */}
              <div className="glass-card overflow-hidden">
                {ledger.entries.length === 0 ? (
                  <div className="text-center py-12">
                    <p className="text-slate-500">No transactions found for this period</p>
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full table-glossy">
                      <thead>
                        <tr>
                          <th>Date</th>
                          <th>Type</th>
                          <th>Ref No</th>
                          <th>Site</th>
                          <th>Description</th>
                          <th className="text-right">Debit (Bills)</th>
                          <th className="text-right">Credit (Payments)</th>
                          <th className="text-right">Balance</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr className="bg-slate-50">
                          <td colSpan="5" className="font-medium text-slate-600">Opening Balance</td>
                          <td className="text-right">{ledger.summary.opening_balance >= 0 ? formatCurrency(ledger.summary.opening_balance) : '-'}</td>
                          <td className="text-right">{ledger.summary.opening_balance < 0 ? formatCurrency(Math.abs(ledger.summary.opening_balance)) : '-'}</td>
                          <td className="text-right font-medium">{formatCurrency(Math.abs(ledger.summary.opening_balance))}</td>
                        </tr>
                        {ledger.entries.map((entry, idx) => (
                          <tr key={idx}>
                            <td>{formatDate(entry.date)}</td>
                            <td>
                              <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium ${
                                entry.type === 'bill' ? 'bg-red-100 text-red-700' : 'bg-emerald-100 text-emerald-700'
                              }`}>
                                {entry.type === 'bill' ? <ArrowUpRight className="w-3 h-3" /> : <ArrowDownRight className="w-3 h-3" />}
                                {entry.type === 'bill' ? 'Bill' : 'Payment'}
                              </span>
                            </td>
                            <td className="font-medium text-slate-800">{entry.ref_no}</td>
                            <td className="text-xs text-slate-500">{entry.site_name || '-'}</td>
                            <td className="text-sm text-slate-600 max-w-48 truncate">
                              {entry.description}
                              {entry.remarks && <p className="text-xs text-slate-400 italic mt-0.5 truncate">{entry.remarks}</p>}
                            </td>
                            <td className="text-right font-medium text-red-600">{entry.debit > 0 ? formatCurrency(entry.debit) : '-'}</td>
                            <td className="text-right font-medium text-emerald-600">{entry.credit > 0 ? formatCurrency(entry.credit) : '-'}</td>
                            <td className="text-right font-bold">{formatCurrency(Math.abs(entry.balance))}</td>
                          </tr>
                        ))}
                        <tr className="bg-slate-100 font-bold">
                          <td colSpan="5">Closing Balance</td>
                          <td className="text-right text-red-600">{formatCurrency(ledger.summary.total_debit)}</td>
                          <td className="text-right text-emerald-600">{formatCurrency(ledger.summary.total_credit)}</td>
                          <td className="text-right text-sky-700">{formatCurrency(Math.abs(ledger.summary.closing_balance))}</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default LedgersPage;
