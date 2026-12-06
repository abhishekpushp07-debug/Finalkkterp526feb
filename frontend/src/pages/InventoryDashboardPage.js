import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { InactiveChip, InactiveHeadingRow, useSiteSegment } from '../components/reports/InactiveSegment';
import { inventoryAPI, formatCurrency } from '../services/api';
import {
  Package, ArrowDownToLine, ArrowUpFromLine, ArrowLeftRight, ClipboardCheck,
  AlertTriangle, Warehouse, TrendingUp, BarChart3
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { CheckStatusBadge } from '../components/checking/CheckStatusBadge';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { toast } from 'sonner';
import PageSkeleton from '../components/PageSkeleton';
import { RejectedBadges } from '../components/RejectedBadge';
import { useAuth } from '../context/AuthContext';

const InventoryDashboardPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const canEdit = hasPermission('operations.inventory.edit') || hasPermission('challan_edit');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [initialLoad, setInitialLoad] = useState(true);
  const [siteFilter, setSiteFilter] = useState('');
  const siteSegment = useSiteSegment('sites', data?.sites);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadDashboard(); }, [siteFilter]);

  const loadDashboard = async () => {
    setLoading(true);
    try {
      const res = await inventoryAPI.getDashboard(siteFilter || undefined);
      setData(res.data);
    } catch { toast.error('Failed to load inventory'); }
    finally { setLoading(false); setInitialLoad(false); }
  };

  const QuickAction = ({ title, icon: Icon, color, onClick, testId }) => (
    <button onClick={onClick} className={`flex flex-col items-center gap-2 p-4 rounded-xl border border-slate-200 hover:shadow-lg transition-all ${color}`} data-testid={testId}>
      <div className="w-12 h-12 rounded-xl bg-white/80 flex items-center justify-center"><Icon className="w-6 h-6" /></div>
      <span className="text-sm font-medium">{title}</span>
    </button>
  );

  // ── INSTANT UI: Show skeleton immediately ──
  if (initialLoad) return <PageSkeleton type="dashboard" />;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#e0f2fe 50%,#f8fafc 100%)' }} data-testid="inventory-dashboard">
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="inventory-title">Inventory Management<RejectedBadges modules={['stock_transactions']} /></h1>
          <p className="text-slate-500 mt-1">Multi-site stock tracking and control</p>
        </div>
        <div style={{ minWidth: 200 }}>
          <MultiSelectDropdown options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))} selected={siteFilter ? [siteFilter] : []} onChange={v => setSiteFilter(v.length === 1 ? v[0] : '')} placeholder="All Sites" allLabel="All Sites" data-testid="filter-site" />
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="glass-card p-5 cursor-pointer hover:-translate-y-1 transition-all" onClick={() => navigate('/inventory/stock')} data-testid="stat-items">
          <div className="flex items-center gap-3 mb-3"><div className="w-10 h-10 rounded-lg bg-gradient-to-br from-sky-400 to-sky-600 flex items-center justify-center"><Package className="w-5 h-5 text-white" /></div></div>
          <h3 className="text-2xl font-bold text-slate-800">{data?.total_items || 0}</h3>
          <p className="text-slate-500 text-sm">Unique Items in Stock</p>
        </div>
        <div className="glass-card p-5" data-testid="stat-value">
          <div className="flex items-center gap-3 mb-3"><div className="w-10 h-10 rounded-lg bg-gradient-to-br from-emerald-400 to-emerald-600 flex items-center justify-center"><TrendingUp className="w-5 h-5 text-white" /></div></div>
          <h3 className="text-2xl font-bold text-slate-800">{formatCurrency(data?.total_value || 0)}</h3>
          <p className="text-slate-500 text-sm">Total Stock Value</p>
        </div>
        <div className="glass-card p-5" data-testid="stat-qty">
          <div className="flex items-center gap-3 mb-3"><div className="w-10 h-10 rounded-lg bg-gradient-to-br from-pink-400 to-pink-600 flex items-center justify-center"><Warehouse className="w-5 h-5 text-white" /></div></div>
          <h3 className="text-2xl font-bold text-slate-800">{(data?.total_qty || 0).toLocaleString('en-IN')}</h3>
          <p className="text-slate-500 text-sm">Total Quantity</p>
        </div>
        <div className="glass-card p-5" data-testid="stat-sites">
          <div className="flex items-center gap-3 mb-3"><div className="w-10 h-10 rounded-lg bg-gradient-to-br from-yellow-400 to-yellow-500 flex items-center justify-center"><BarChart3 className="w-5 h-5 text-white" /></div></div>
          <h3 className="text-2xl font-bold text-slate-800">{data?.sites?.length || 0}</h3>
          <p className="text-slate-500 text-sm">Sites with Stock</p>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="glass-card p-6">
        <h2 className="text-lg font-semibold text-slate-800 mb-4">Quick Actions</h2>
        <div className="grid grid-cols-2 md:grid-cols-6 gap-4">
          <QuickAction title="Receive (GRN)" icon={ArrowDownToLine} color="hover:bg-emerald-50 hover:text-emerald-700 hover:border-emerald-200" onClick={() => navigate('/inventory/grn/new')} testId="action-grn" />
          <QuickAction title="Issue / Consume" icon={ArrowUpFromLine} color="hover:bg-red-50 hover:text-red-700 hover:border-red-200" onClick={() => navigate('/inventory/consumption/new')} testId="action-consume" />
          <QuickAction title="Vehicle fuel" icon={ArrowUpFromLine} color="hover:bg-teal-50 hover:text-teal-700 hover:border-teal-200" onClick={() => navigate('/inventory/vehicle-fuel')} testId="action-vehicle-fuel" />
          <QuickAction title="Transfer" icon={ArrowLeftRight} color="hover:bg-sky-50 hover:text-sky-700 hover:border-sky-200" onClick={() => navigate('/inventory/transfer/new')} testId="action-transfer" />
          <QuickAction title="Adjustment" icon={ClipboardCheck} color="hover:bg-yellow-50 hover:text-yellow-700 hover:border-yellow-200" onClick={() => navigate('/inventory/adjustment/new')} testId="action-adjust" />
          <QuickAction title="Physical Count" icon={ClipboardCheck} color="hover:bg-teal-50 hover:text-teal-700 hover:border-teal-200" onClick={() => navigate('/inventory/stock-count')} testId="action-stock-count" />
          <QuickAction title="Stock Ledger" icon={Package} color="hover:bg-amber-50 hover:text-amber-700 hover:border-amber-200" onClick={() => navigate('/inventory/ledger')} testId="action-ledger" />
          <QuickAction title="Reports" icon={BarChart3} color="hover:bg-purple-50 hover:text-purple-700 hover:border-purple-200" onClick={() => navigate('/inventory/reports')} testId="action-reports" />
        </div>
      </div>

      {/* Site-wise Stock */}
      {data?.sites?.length > 0 && (
        <div className="glass-card overflow-hidden">
          <div className="p-4 border-b border-slate-100"><h2 className="text-lg font-semibold text-slate-800">Site-wise Stock Summary</h2></div>
          <div className="overflow-x-auto">
            <table className="w-full table-glossy">
              <thead><tr><th>Site</th><th className="text-right">Items</th><th className="text-right">Total Value</th><th className="text-right">Low Stock</th></tr></thead>
              <tbody>
                {(siteSegment?.rows || data.sites).map((s, i) => (
                  <React.Fragment key={s.site_id}>
                  {siteSegment && i === siteSegment.split && <InactiveHeadingRow colSpan={4} testId="inventory-sites-inactive-heading" />}
                  <tr className="cursor-pointer hover:bg-sky-50/50" onClick={() => { setSiteFilter(s.site_id); navigate('/inventory/stock'); }}>
                    <td className="font-medium text-slate-800">{s.site_name}<InactiveChip status={siteSegment && i >= siteSegment.split ? 'inactive' : 'active'} testId={`inventory-sites-inactive-chip-${s.site_id}`} /></td>
                    <td className="text-right">{s.item_count}</td>
                    <td className="text-right font-medium text-emerald-600">{formatCurrency(s.total_value)}</td>
                    <td className="text-right">
                      {s.low_stock_count > 0 ? (
                        <div className="text-red-600 font-bold flex items-center justify-end gap-1">
                          <AlertTriangle className="w-4 h-4" />{s.low_stock_count}
                        </div>
                      ) : (
                        <span className="text-slate-400">0</span>
                      )}
                    </td>
                  </tr>
                  </React.Fragment>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Recent Transactions */}
      {data?.recent_transactions?.length > 0 && (
        <div className="glass-card overflow-hidden">
          <div className="p-4 border-b border-slate-100 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-800">Recent Transactions</h2>
            <Button variant="outline" size="sm" onClick={() => navigate('/inventory/transactions')}>View All</Button>
          </div>
          <div className="divide-y divide-slate-100">
            {data.recent_transactions.map(t => (
              <div key={t.id} className={`p-4 flex items-center justify-between ${t.checked_status === 'unchecked' ? 'bg-red-50/30 border-l-4 border-red-400' : ''}`}>
                <div className="flex items-center gap-3">
                  <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                    t.txn_type?.includes('grn') || t.txn_type?.includes('transfer_in') ? 'bg-emerald-100 text-emerald-600' :
                    t.txn_type?.includes('consumption') || t.txn_type?.includes('transfer_out') ? 'bg-red-100 text-red-600' :
                    'bg-yellow-100 text-yellow-600'
                  }`}>
                    {t.txn_type?.includes('grn') || t.txn_type?.includes('transfer_in') ? <ArrowDownToLine className="w-4 h-4" /> :
                     t.txn_type?.includes('consumption') || t.txn_type?.includes('transfer_out') ? <ArrowUpFromLine className="w-4 h-4" /> :
                     <ClipboardCheck className="w-4 h-4" />}
                  </div>
                  <div>
                    <p className="font-medium text-slate-800 text-sm">{t.txn_no} <span className="text-xs text-slate-400 capitalize">({t.txn_type?.replace('_', ' ')})</span></p>
                    <p className="text-xs text-slate-500">{t.site_name} · {t.txn_date}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  {canEdit && ['consumption', 'issue', 'adjustment_plus', 'adjustment_minus'].includes(t.txn_type) && !t.source_bill_id && !t.source_challan_id && !t.transfer_id && t.usage_type !== 'vehicle_fuel' &&
                    <Link to={`/inventory/entries/${t.id}/edit`} className="tap-32 text-xs font-semibold text-teal-700 underline" data-testid={`inventory-recent-edit-${t.id}`}>Edit</Link>}
                  <CheckStatusBadge status={t.checked_status} testId={`inventory-recent-status-${t.id}`} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!data?.sites?.length && !loading && (
        <div className="glass-card p-16 text-center">
          <Package className="w-20 h-20 mx-auto text-slate-300 mb-4" />
          <h2 className="text-xl font-bold text-slate-800 mb-2">No Inventory Data Yet</h2>
          <p className="text-slate-500 mb-4">Start by receiving materials using GRN</p>
          <Button onClick={() => navigate('/inventory/grn/new')} className="btn-glossy-primary"><ArrowDownToLine className="w-4 h-4 mr-2" />Create First GRN</Button>
        </div>
      )}
      </div>
    </div>
  );
};

export default InventoryDashboardPage;
