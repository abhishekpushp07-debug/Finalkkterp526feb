import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { dashboardAPI, formatCurrency } from '../services/api';
import { 
  FileText, Receipt, CreditCard, Wallet, AlertCircle, Users, 
  TrendingUp, ArrowRight, Plus, CheckCircle, XCircle, Clock
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';

const DashboardPage = () => {
  const navigate = useNavigate();
  const { user, hasPermission } = useAuth();
  const { selectedSite, sites } = useSite();
  const [stats, setStats] = useState(null);
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboard();
  }, []);

  const loadDashboard = async () => {
    try {
      const [statsRes, activityRes] = await Promise.all([
        dashboardAPI.getStats(),
        dashboardAPI.getRecentActivity(10)
      ]);
      setStats(statsRes.data);
      setActivities(activityRes.data.activities || []);
    } catch (error) {
      console.error('Failed to load dashboard:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  const StatCard = ({ title, value, subValue, icon: Icon, color, onClick }) => (
    <div 
      onClick={onClick}
      className={`glass-card p-6 cursor-pointer hover:-translate-y-1 transition-all duration-300 ${onClick ? 'hover:shadow-xl' : ''}`}
      data-testid={`stat-${title.toLowerCase().replace(/\s/g, '-')}`}
    >
      <div className="flex items-start justify-between mb-4">
        <div className={`w-12 h-12 rounded-xl ${color} flex items-center justify-center`}>
          <Icon className="w-6 h-6 text-white" />
        </div>
        {subValue !== undefined && subValue > 0 && (
          <span className="unchecked-badge flex items-center gap-1">
            <AlertCircle className="w-3 h-3" />
            {subValue} unchecked
          </span>
        )}
      </div>
      <h3 className="text-3xl font-bold text-slate-800">{value}</h3>
      <p className="text-slate-500 mt-1">{title}</p>
    </div>
  );

  const QuickAction = ({ title, icon: Icon, color, onClick }) => (
    <button
      onClick={onClick}
      className={`flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-transparent hover:shadow-lg transition-all duration-300 ${color}`}
      data-testid={`quick-action-${title.toLowerCase().replace(/\s/g, '-')}`}
    >
      <Icon className="w-5 h-5" />
      <span className="font-medium">{title}</span>
      <ArrowRight className="w-4 h-4 ml-auto" />
    </button>
  );

  const getActivityIcon = (type) => {
    switch (type) {
      case 'challan': return FileText;
      case 'bill': return Receipt;
      case 'payment': return CreditCard;
      default: return Clock;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'converted': return 'text-sky-600 bg-sky-50';
      case 'approved': return 'text-emerald-600 bg-emerald-50';
      case 'submitted': return 'text-yellow-600 bg-yellow-50';
      case 'rejected': return 'text-red-600 bg-red-50';
      default: return 'text-slate-600 bg-slate-50';
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  return (
    <div className="space-y-8 animate-slide-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-slate-800">
            Welcome, {user?.name}!
          </h1>
          <p className="text-slate-500 mt-1">
            {selectedSite ? `Currently viewing: ${selectedSite.name}` : 'Select a site to get started'}
          </p>
        </div>
        {!selectedSite && sites.length > 0 && (
          <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4 flex items-center gap-3">
            <AlertCircle className="w-5 h-5 text-yellow-600 flex-shrink-0" />
            <p className="text-sm text-yellow-800">
              Please select a site from the sidebar to create entries
            </p>
          </div>
        )}
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="Challans"
          value={stats?.challans?.total || 0}
          subValue={stats?.challans?.unchecked || 0}
          icon={FileText}
          color="bg-gradient-to-br from-sky-400 to-sky-600"
          onClick={() => navigate('/challans')}
        />
        <StatCard
          title="Bills"
          value={formatCurrency(stats?.bills?.total_amount || 0)}
          subValue={stats?.bills?.unchecked || 0}
          icon={Receipt}
          color="bg-gradient-to-br from-pink-400 to-pink-600"
          onClick={() => navigate('/bills')}
        />
        <StatCard
          title="Payments"
          value={formatCurrency(stats?.payments?.total_amount || 0)}
          subValue={stats?.payments?.unchecked || 0}
          icon={CreditCard}
          color="bg-gradient-to-br from-emerald-400 to-emerald-600"
          onClick={() => navigate('/payments')}
        />
        <StatCard
          title="Receipts"
          value={formatCurrency(stats?.receipts?.total_amount || 0)}
          icon={TrendingUp}
          color="bg-gradient-to-br from-yellow-400 to-yellow-500"
          onClick={() => navigate('/receipts')}
        />
      </div>

      {/* Alert Bar */}
      {(stats?.total_unchecked > 0 || stats?.pending_users > 0) && (
        <div className="glass-card p-4 border-l-4 border-red-500 bg-red-50/50">
          <div className="flex flex-wrap items-center gap-4">
            <AlertCircle className="w-6 h-6 text-red-500" />
            <div className="flex-1">
              <p className="font-medium text-slate-800">Attention Required</p>
              <p className="text-sm text-slate-600">
                {stats?.total_unchecked > 0 && `${stats.total_unchecked} unchecked entries pending verification. `}
                {stats?.pending_users > 0 && `${stats.pending_users} users awaiting approval.`}
              </p>
            </div>
            <div className="flex gap-2">
              {stats?.total_unchecked > 0 && hasPermission('checking_view') && (
                <Button 
                  onClick={() => navigate('/checking')}
                  variant="outline"
                  className="text-red-600 border-red-200 hover:bg-red-50"
                  data-testid="view-unchecked-btn"
                >
                  View Unchecked
                </Button>
              )}
              {stats?.pending_users > 0 && hasPermission('user_approve') && (
                <Button 
                  onClick={() => navigate('/settings/users')}
                  variant="outline"
                  className="text-red-600 border-red-200 hover:bg-red-50"
                  data-testid="approve-users-btn"
                >
                  Approve Users
                </Button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Quick Actions & Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Quick Actions */}
        <div className="glass-card p-6">
          <h2 className="text-lg font-bold text-slate-800 mb-4">Quick Actions</h2>
          <div className="space-y-3">
            {hasPermission('challan_create') && selectedSite && (
              <QuickAction
                title="New Challan"
                icon={Plus}
                color="hover:bg-sky-50 hover:text-sky-700"
                onClick={() => navigate('/challans/new')}
              />
            )}
            {hasPermission('bill_create') && (
              <QuickAction
                title="New Bill"
                icon={Receipt}
                color="hover:bg-pink-50 hover:text-pink-700"
                onClick={() => navigate('/bills/new')}
              />
            )}
            {hasPermission('payment_create') && (
              <QuickAction
                title="New Payment"
                icon={CreditCard}
                color="hover:bg-emerald-50 hover:text-emerald-700"
                onClick={() => navigate('/payments/new')}
              />
            )}
            {hasPermission('checking_view') && (
              <QuickAction
                title="Checking Dashboard"
                icon={CheckCircle}
                color="hover:bg-yellow-50 hover:text-yellow-700"
                onClick={() => navigate('/checking')}
              />
            )}
          </div>
        </div>

        {/* Recent Activity */}
        <div className="lg:col-span-2 glass-card p-6">
          <h2 className="text-lg font-bold text-slate-800 mb-4">Recent Activity</h2>
          {activities.length === 0 ? (
            <div className="text-center py-8 text-slate-500">
              <Clock className="w-12 h-12 mx-auto mb-3 text-slate-300" />
              <p>No recent activity</p>
            </div>
          ) : (
            <div className="space-y-3">
              {activities.map((activity, index) => {
                const Icon = getActivityIcon(activity.type);
                return (
                  <div 
                    key={index}
                    className="flex items-center gap-4 p-3 rounded-xl hover:bg-slate-50 transition-colors"
                  >
                    <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                      activity.type === 'challan' ? 'bg-sky-100 text-sky-600' :
                      activity.type === 'bill' ? 'bg-pink-100 text-pink-600' :
                      'bg-emerald-100 text-emerald-600'
                    }`}>
                      <Icon className="w-5 h-5" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-slate-800 truncate">{activity.title}</p>
                      <p className="text-sm text-slate-500">
                        {activity.amount ? formatCurrency(activity.amount) : activity.status}
                      </p>
                    </div>
                    {activity.status && (
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(activity.status)}`}>
                        {activity.status}
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
