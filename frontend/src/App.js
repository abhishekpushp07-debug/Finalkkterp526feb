import React, { Suspense, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { SiteProvider } from './context/SiteContext';
import { Toaster } from './components/ui/sonner';
import { ErrorBoundary } from './components/ErrorBoundary';
import { SessionRecovery } from './components/SessionRecovery';
// Scroll debugging is fetched only when the address asks for it (?debugScroll); everyone else never downloads it.
const DEBUG_SCROLL = new URLSearchParams(window.location.search).has('debugScroll');
const ScrollDebugBanner = React.lazy(() => import('./components/ScrollDebugBanner'));

// A screen's code that fails to arrive (busy gateway, flaky phone network) is fetched again before giving up.
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
// After a new release the old screen files are gone: one quiet reload (at most once a minute) picks up the new ones.
const RELOAD_KEY = 'sp-code-reload-at';
const staleCode = err => /Loading (CSS )?chunk|dynamically imported module|Unexpected token '<'/i.test(`${err?.name} ${err?.message}`);
const reloadOnce = err => {
  const last = Number(sessionStorage.getItem(RELOAD_KEY) || 0);
  if (!staleCode(err) || Date.now() - last < 60000) throw err;
  sessionStorage.setItem(RELOAD_KEY, String(Date.now()));
  window.location.reload();
  return new Promise(() => {});
};
// Code already in memory is drawn at once: React otherwise keeps a just-shown loader on screen for another 300ms.
const lazyRetry = load => {
  let ready = null;
  const fetchCode = () => load().catch(() => pause(1200).then(load)).catch(() => pause(3500).then(load)).then(m => (ready = m));
  const Lazy = React.lazy(() => fetchCode().catch(reloadOnce));   // only opening a screen may reload, never a background warm-up
  const Screen = props => {
    const [Ready] = React.useState(() => ready?.default);
    return Ready ? <Ready {...props} /> : <Lazy {...props} />;
  };
  Screen.preload = () => fetchCode().catch(() => {});
  return Screen;
};

// ── Auth pages — eager (always needed) ──────────────────────────────────
import LoginPage from './pages/LoginPage';
const CompanySignupPage = lazyRetry(() => import('./pages/CompanySignupPage'));
const EmployeeSignupPage = lazyRetry(() => import('./pages/EmployeeSignupPage'));
import UnknownRoutePage from './pages/UnknownRoutePage';

// Common-screen code warm-up after login lives in services/routePrefetch.js (delayed, skips slow/data-saver).

// ── ALL other pages — lazy (loaded only when visited) ───────────────────
// This splits the bundle into 80+ small chunks → 60-70% faster initial load
const DashboardPage          = lazyRetry(() => import(/* webpackChunkName: "dashboard" */ './pages/DashboardPage'));
const ChallansPage           = lazyRetry(() => import('./pages/ChallansPage'));
const ChallanFormPage        = lazyRetry(() => import('./pages/ChallanFormPage'));
const BillsPage              = lazyRetry(() => import('./pages/BillsPage'));
const BillFormPage           = lazyRetry(() => import('./pages/BillFormPage'));
const PaymentsPage           = lazyRetry(() => import('./pages/PaymentsPage'));
const PaymentFormPage        = lazyRetry(() => import('./pages/PaymentFormPage'));
const PaymentDetailPage      = lazyRetry(() => import('./pages/PaymentDetailPage'));
const ExpensesPage           = lazyRetry(() => import('./pages/ExpensesPage'));
const ExpenseFormPage        = lazyRetry(() => import('./pages/ExpenseFormPage'));
const ExpenseDetailPage      = lazyRetry(() => import('./pages/ExpenseDetailPage'));
const ReceiptsPage           = lazyRetry(() => import('./pages/ReceiptsPage'));
const ReceiptFormPage        = lazyRetry(() => import('./pages/ReceiptFormPage'));
const ReceiptDetailPage      = lazyRetry(() => import('./pages/ReceiptDetailPage'));
const AccessControlPage      = lazyRetry(() => import('./pages/AccessControlPage'));
const GlobalAuditPage        = lazyRetry(() => import('./pages/GlobalAuditPage'));
const CompanyResetPage       = lazyRetry(() => import('./pages/CompanyResetPage'));
const SourceReportsPage      = lazyRetry(() => import('./pages/SourceReportsPage'));
const VehicleFuelPage        = lazyRetry(() => import('./pages/VehicleFuelPage'));
const CheckingPage           = lazyRetry(() => import('./pages/CheckingPage'));
const LedgersPage            = lazyRetry(() => import('./pages/LedgersPage'));
const ReportsPage            = lazyRetry(() => import('./pages/ReportsPage'));
const ChallanDetailPage      = lazyRetry(() => import('./pages/ChallanDetailPage'));
const BillDetailPage         = lazyRetry(() => import('./pages/BillDetailPage'));
const UsersPage              = lazyRetry(() => import('./pages/UsersPage'));
const PartiesPage            = lazyRetry(() => import('./pages/PartiesPage'));
const ProjectsSitesPage      = lazyRetry(() => import('./pages/ProjectsSitesPage'));
const InactiveSitesPage      = lazyRetry(() => import('./pages/InactiveSitesPage'));
const AndroidAppPage         = lazyRetry(() => import('./pages/AndroidAppPage'));
const ClientPortalPage       = lazyRetry(() => import('./pages/ClientPortalPage'));
const SecurityPage           = lazyRetry(() => import('./pages/SecurityPage'));
const AccountPage            = lazyRetry(() => import('./pages/AccountPage'));
const DeleteAccountPage      = lazyRetry(() => import('./pages/DeleteAccountPage')), PrivacyPage = lazyRetry(() => import('./pages/PrivacyPage'));
const ItemsPage              = lazyRetry(() => import('./pages/ItemsPage'));
const BanksPage              = lazyRetry(() => import('./pages/BanksPage'));
const OpeningBalancesPage = lazyRetry(() => import('./pages/OpeningBalancesPage'));
const DesignationsPage       = lazyRetry(() => import('./pages/DesignationsPage'));
const LoansPage              = lazyRetry(() => import('./pages/LoansPage'));
const StaffAdvancesPage      = lazyRetry(() => import('./pages/StaffAdvancesPage'));
const AuditTrailPage         = lazyRetry(() => import('./pages/AuditTrailPage'));
const MastersPage            = lazyRetry(() => import('./pages/MastersPage'));
const InventoryDashboardPage = lazyRetry(() => import('./pages/InventoryDashboardPage'));
const InventoryStockPage     = lazyRetry(() => import('./pages/InventoryStockPage'));
const StockLedgerPage        = lazyRetry(() => import('./pages/StockLedgerPage'));
const InventoryReportsPage   = lazyRetry(() => import('./pages/InventoryReportsPage'));
const GRNFormPage            = lazyRetry(() => import('./pages/GRNFormPage'));
const ConsumptionFormPage    = lazyRetry(() => import('./pages/ConsumptionFormPage'));
const ConsumptionDetailPage  = lazyRetry(() => import('./pages/ConsumptionDetailPage'));
const StockEntryEditPage = lazyRetry(() => import('./pages/StockEntryEditPage'));
const TransferFormPage       = lazyRetry(() => import('./pages/TransferFormPage'));
const AdjustmentFormPage     = lazyRetry(() => import('./pages/AdjustmentFormPage'));
const ReportsCenterPage      = lazyRetry(() => import('./pages/ReportsCenterPage'));
const SimpleReportsPage      = lazyRetry(() => import('./pages/SimpleReportsPage'));
const ExpenseReportsPage     = lazyRetry(() => import('./pages/ExpenseReportsPage'));
const InventoryReportsNewPage= lazyRetry(() => import('./pages/InventoryReportsNewPage'));
const ReportsHubPage         = lazyRetry(() => import('./pages/ReportsHubPage'));
const DetailedReportsPage    = lazyRetry(() => import('./pages/DetailedReportsPage'));
const StockCountPage         = lazyRetry(() => import('./pages/StockCountPage'));
const SiteTransfersPage      = lazyRetry(() => import('./pages/SiteTransfersPage'));
const SiteTransferFormPage   = lazyRetry(() => import('./pages/SiteTransferFormPage'));
const SiteTransferDetailPage = lazyRetry(() => import('./pages/SiteTransferDetailPage'));
const OutstandingPayablesPage  = lazyRetry(() => import('./pages/OutstandingPayablesPage'));
const OutstandingReceivablesPage = lazyRetry(() => import('./pages/OutstandingReceivablesPage'));
const SiteTransferReportsPage= lazyRetry(() => import('./pages/SiteTransferReportsPage'));
const SiteTransferKPIPage    = lazyRetry(() => import('./pages/SiteTransferKPIPage'));
const WalletSetupPage        = lazyRetry(() => import('./pages/WalletSetupPage'));
const RoznamchaLedgerPage    = lazyRetry(() => import('./pages/RoznamchaLedgerPage'));
const RoznamchaTransferPage  = lazyRetry(() => import('./pages/RoznamchaTransferPage'));
const RoznamchaExpenseReviewPage = lazyRetry(() => import('./pages/RoznamchaExpenseReviewPage'));
const RoznamchaReportsPage   = lazyRetry(() => import('./pages/RoznamchaReportsPage'));
const CashDayBookPage        = lazyRetry(() => import('./pages/CashDayBookPage'));
const MaterialRatesPage      = lazyRetry(() => import('./pages/insights/MaterialRatesPage'));
const LowStockPage           = lazyRetry(() => import('./pages/insights/LowStockPage'));
const StockTablePage         = lazyRetry(() => import('./pages/insights/StockTablePage'));
const P2DashboardPage        = lazyRetry(() => import('./pages/P2DashboardPage'));
const P2DealFormPage         = lazyRetry(() => import('./pages/P2DealFormPage'));
const P2DealDetailPage       = lazyRetry(() => import('./pages/P2DealDetailPage'));
const FDPage                 = lazyRetry(() => import('./pages/FDPage'));
const BGPage                 = lazyRetry(() => import('./pages/BGPage'));
const FDBGReportsPage        = lazyRetry(() => import('./pages/FDBGReportsPage'));
const P2ReportsPage          = lazyRetry(() => import('./pages/P2ReportsPage'));
const SalaryHomePage         = lazyRetry(() => import('./pages/SalaryModulePage').then(m => ({ default: m.SalaryHomePage })));
const StaffMasterPage        = lazyRetry(() => import('./pages/SalaryModulePage').then(m => ({ default: m.StaffMasterPage })));
const SalaryHaazriPage       = lazyRetry(() => import('./pages/SalaryHaazriPage'));
const SalaryBankFilePage     = lazyRetry(() => import('./pages/SalaryBankFilePage'));
const SalarySlipSendPage     = lazyRetry(() => import('./pages/SalarySlipSendPage'));
const PayrollRunPage         = lazyRetry(() => import('./pages/SalaryModulePage').then(m => ({ default: m.PayrollRunPage })));
const SalarySlipsPage        = lazyRetry(() => import('./pages/SalaryModulePage').then(m => ({ default: m.SalarySlipsPage })));
const StaffLedgerPage        = lazyRetry(() => import('./pages/SalaryModulePage').then(m => ({ default: m.StaffLedgerPage })));
const SalaryReportsPage      = lazyRetry(() => import('./pages/SalaryModulePage').then(m => ({ default: m.SalaryReportsPage })));
const SalaryPaymentsPage     = lazyRetry(() => import('./pages/SalaryModulePage').then(m => ({ default: m.SalaryPaymentsPage })));
const BackupPage             = lazyRetry(() => import('./pages/BackupPage'));
const MonthlyLenderStatementsPage = lazyRetry(() => import('./pages/MonthlyLenderStatementsPage'));
const OtherIncomePage        = lazyRetry(() => import('./pages/OtherIncomePage'));
const TaxOfficePage          = lazyRetry(() => import('./pages/TaxOfficePage'));
const OtherExpensesPage      = lazyRetry(() => import('./pages/OtherExpensesPage'));
const CompanyReportPage      = lazyRetry(() => import('./pages/CompanyReportPage'));
const BudgetPage             = lazyRetry(() => import('./pages/BudgetPage'));
const MarketRatesPage        = lazyRetry(() => import('./pages/MarketRatesPage'));
const WP_OverviewPage        = lazyRetry(() => import('./pages/WP_OverviewPage'));
const WP_MatrixPage          = lazyRetry(() => import('./pages/WP_MatrixPage'));
const WP_StageDetailPage     = lazyRetry(() => import('./pages/WP_StageDetailPage'));
const WP_BOQPage             = lazyRetry(() => import('./pages/WP_BOQPage'));
const WP_MaterialPlanningPage= lazyRetry(() => import('./pages/WP_MaterialPlanningPage'));
const WP_ReportsPage         = lazyRetry(() => import('./pages/WP_ReportsPage'));
const RealStockStatusPage    = lazyRetry(() => import('./pages/RealStockStatusPage'));
const WP_ApprovalsPage       = lazyRetry(() => import('./pages/WP_ApprovalsPage'));
const WP_TemplatePage        = lazyRetry(() => import('./pages/WP_TemplatePage'));
const SeedCenterPage         = lazyRetry(() => import('./pages/SeedCenterPage'));
const CIDashboardPage        = lazyRetry(() => import('./pages/CIDashboardPage'));
const EmployeeTrackingPage   = lazyRetry(() => import('./pages/EmployeeTrackingPage'));
const DrivePage              = lazyRetry(() => import('./pages/DrivePage'));
const OwnerAlertsPage        = lazyRetry(() => import('./pages/OwnerAlertsPage'));
const UniversalReportPage   = lazyRetry(() => import('./pages/UniversalReportPage'));
const DuesBookPage          = lazyRetry(() => import('./pages/DuesBookPage'));
const TdsRegisterPage       = lazyRetry(() => import('./pages/TdsRegisterPage'));
const StorageUsagePage       = lazyRetry(() => import('./pages/StorageUsagePage'));
const PcPage                 = lazyRetry(() => import('./pages/PcPage'));
const LabourRegisterPage     = lazyRetry(() => import('./pages/LabourRegisterPage'));
const TripRegisterPage       = lazyRetry(() => import('./pages/TripRegisterPage'));
const KirayaRegisterPage     = lazyRetry(() => import('./pages/KirayaRegisterPage'));
const FeeRegisterPage        = lazyRetry(() => import('./pages/FeeRegisterPage'));
const GovtDemandPage         = lazyRetry(() => import('./pages/GovtDemandPage'));
const SubcontractReportPage  = lazyRetry(() => import('./pages/SubcontractReportPage'));
const PcFormPage             = lazyRetry(() => import('./pages/PcFormPage'));
const PcOfficersPage         = lazyRetry(() => import('./pages/PcOfficersPage'));
const PcReportsPage          = lazyRetry(() => import('./pages/PcReportsPage'));
const AuditBookPage          = lazyRetry(() => import('./pages/AuditBookPage'));
const CaPortalPage           = lazyRetry(() => import('./pages/CaPortalPage'));
const MorningMailLinkPage    = lazyRetry(() => import('./pages/MorningMailLinkPage'));
const CaOnlyPage             = lazyRetry(() => import('./pages/CaOnlyPage'));
const CategoryKharchReportPage = lazyRetry(() => import('./pages/CategoryKharchReportPage'));

// ── CEO Control Center pages ─────────────────────────────────────────────
const CeoLayout          = lazyRetry(() => import('./components/CeoLayout'));
const CeoDashboardPage   = lazyRetry(() => import('./pages/CeoDashboardPage'));
const CeoCompaniesPage   = lazyRetry(() => import('./pages/CeoCompaniesPage'));
const CeoCompanyPage     = lazyRetry(() => import('./pages/CeoCompanyPage'));
const CeoAlertsPage      = lazyRetry(() => import('./pages/CeoAlertsPage'));
const CeoBroadcastPage   = lazyRetry(() => import('./pages/CeoBroadcastPage'));
const CeoSupportPage     = lazyRetry(() => import('./pages/CeoSupportPage'));
const CeoReportMigrationPage = lazyRetry(() => import('./pages/CeoReportMigrationPage'));

// Opening the app straight on one of these screens: its code is fetched while the sign-in is being verified
// (it used to start only after the answer came back). Same import() as the route, so nothing is downloaded twice.
const FIRST_SCREENS = {
  '/': DashboardPage, '/dashboard': DashboardPage, '/challans': ChallansPage, '/bills': BillsPage, '/payments': PaymentsPage,
  '/expenses': ExpensesPage, '/receipts': ReceiptsPage, '/checking': CheckingPage, '/ledgers': LedgersPage, '/reports': SimpleReportsPage,
  '/company-report': CompanyReportPage, '/salary': SalaryHomePage, '/inventory': InventoryDashboardPage, '/drive': DrivePage,
  '/employee-tracking': EmployeeTrackingPage, '/roznamcha/wallets': WalletSetupPage, '/settings/parties': PartiesPage,
};
if (typeof window !== 'undefined') {
  const firstPath = window.location.pathname.replace(/\/+$/, '') || '/';
  // On the login screen the dashboard's code arrives while the phone number is being typed.
  if (firstPath === '/login') DashboardPage.preload();
  else if (window.localStorage.getItem('token')) FIRST_SCREENS[firstPath]?.preload();
}

// Layout & Components
// App frame (sidebar, search, history) is its own file: the login screen opens without it, and it is fetched
// right away for a signed-in visit or while the phone number is typed, so it is ready when the first screen is.
const Layout = lazyRetry(() => import('./components/Layout'));
if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/ceo')
  && (window.location.pathname.startsWith('/login') || window.localStorage.getItem('token'))) Layout.preload();
import { PermissionGate } from './components/PermissionGate';
import { DirectBillGate } from './components/bills/DirectBillSwitch';

// ── Page loading skeleton ─────────────────────────────────────────────────
const PageLoader = () => (
  <div style={{
    minHeight:'100vh', display:'flex', flexDirection:'column',
    alignItems:'center', justifyContent:'center',
    background:'linear-gradient(160deg,#f8fafc,#f1f5f9)',
    gap:16,
  }}>
    <div style={{
      width:44, height:44, borderRadius:12,
      background:'linear-gradient(135deg,#0d9488,#7c3aed,#ec4899)',
      padding:3, boxShadow:'0 8px 24px rgba(13,148,136,0.2)',
      animation:'pulse 1.5s ease-in-out infinite',
    }}>
      <img src="/sitepe-logo.png" alt="" style={{ width:'100%',height:'100%',borderRadius:9,display:'block' }} />
    </div>
    <div style={{ display:'flex', gap:6 }}>
      {[0,1,2].map(i => (
        <div key={i} style={{
          width:8, height:8, borderRadius:'50%',
          background:'linear-gradient(135deg,#0d9488,#7c3aed)',
          animation:`bounce 1.2s ease-in-out infinite`,
          animationDelay:`${i*0.15}s`,
        }}/>
      ))}
    </div>
    <p data-testid="page-loader" style={{ fontSize:12, fontWeight:600, color:'#64748b', margin:0 }}>Loading…</p>
    <style>{`
      @keyframes pulse{0%,100%{opacity:1}50%{opacity:0.6}}
      @keyframes bounce{0%,100%{transform:translateY(0);opacity:0.4}50%{transform:translateY(-6px);opacity:1}}
    `}</style>
  </div>
);

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const { isAuthenticated, loading, sessionError, token, user } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-50 via-sky-50/30 to-pink-50/20">
        <div className="text-center">
          <div className="animate-spin w-12 h-12 border-4 border-sky-500 border-t-transparent rounded-full mx-auto mb-4" />
          <p className="text-slate-500">Loading...</p>
        </div>
      </div>
    );
  }
  
  if (sessionError && token) return <SessionRecovery />;

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  // A CA's own sign-in opens only the Audit (CA) book, whatever the address says.
  if (user?.ca_only) return <CaOnlyPage />;
  
  return children;
};

// Public Route (redirect if authenticated)
const PublicRoute = ({ children }) => {
  const { isAuthenticated, loading, user, sessionError, token } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-50 via-sky-50/30 to-pink-50/20">
        <div className="animate-spin w-12 h-12 border-4 border-sky-500 border-t-transparent rounded-full" />
      </div>
    );
  }
  
  if (sessionError && token) return <SessionRecovery />;

  if (isAuthenticated) {
    // CEO users go straight to CEO dashboard, not normal app
    const isCeo = user?.is_ceo || (() => {
      try { return JSON.parse(atob((localStorage.getItem('token')||'').split('.')[1]))?.is_ceo; } catch { return false; }
    })();
    return <Navigate to={isCeo ? '/ceo' : '/dashboard'} replace />;
  }
  
  return children;
};

// CEO Guard — decode JWT directly to avoid state timing issues
const CeoGuard = () => {
  const { user, token } = useAuth();
  // Decode JWT directly (handles state timing where user not yet updated)
  const isCeo = React.useMemo(() => {
    if (user?.is_ceo) return true;
    if (!token) return false;
    try {
      const payload = JSON.parse(atob(token.split('.')[1]));
      return payload?.is_ceo === true;
    } catch { return false; }
  }, [user, token]);
  if (!isCeo) return <Navigate to="/dashboard" replace />;
  return <React.Suspense fallback={<PageLoader />}><CeoLayout /></React.Suspense>;
};

// Placeholder pages for modules not yet fully implemented
function AppRoutes() {
  return (
    <Suspense fallback={<PageLoader />}>
    <Routes>
      {/* Public Routes */}
      <Route path="/login" element={<PublicRoute><LoginPage /></PublicRoute>} />
      <Route path="/signup/company" element={<PublicRoute><CompanySignupPage /></PublicRoute>} />
      <Route path="/signup/employee" element={<PublicRoute><EmployeeSignupPage /></PublicRoute>} />
      <Route path="/ca/:token" element={<CaPortalPage />} />{/* A CA's secret link: its own access code, no SitePe sign-in */}
      <Route path="/morning-mail/confirm" element={<MorningMailLinkPage />} />{/* the confirm / stop links inside the morning Control email */}
      <Route path="/morning-mail/stop" element={<MorningMailLinkPage />} />
      <Route path="/delete-account" element={<DeleteAccountPage />} /><Route path="/privacy" element={<PrivacyPage />} />{/* public, for the Play Store listing */}

      {/* ── CEO Control Center (isolated namespace) ── */}
      <Route path="/ceo" element={<ProtectedRoute><CeoGuard /></ProtectedRoute>}>
        <Route index element={<CeoDashboardPage />} />
        <Route path="companies" element={<CeoCompaniesPage />} />
        <Route path="company/:companyId" element={<CeoCompanyPage />} />
        <Route path="broadcasts" element={<CeoBroadcastPage />} />
        <Route path="alerts" element={<CeoAlertsPage />} />
        <Route path="support" element={<CeoSupportPage />} />
        <Route path="reports" element={<CeoReportMigrationPage />} />
      </Route>
      
      {/* Protected Routes */}
      <Route path="/" element={<ProtectedRoute><SiteProvider><Layout /></SiteProvider></ProtectedRoute>}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        
        {/* Challans */}
        <Route path="challans" element={<PermissionGate permission="challan_view"><ChallansPage /></PermissionGate>} />
        <Route path="challans/new" element={<PermissionGate permission="challan_create"><ChallanFormPage /></PermissionGate>} />
        <Route path="challans/:id" element={<PermissionGate permission="challan_view"><ChallanDetailPage /></PermissionGate>} />
        <Route path="challans/:id/edit" element={<PermissionGate permission="challan_edit"><ChallanFormPage /></PermissionGate>} />
        
        {/* Bills */}
        <Route path="bills" element={<PermissionGate permission="bill_view"><BillsPage /></PermissionGate>} />
        <Route path="bills/new" element={<PermissionGate permission="bill_create"><DirectBillGate><BillFormPage /></DirectBillGate></PermissionGate>} />
        <Route path="bills/:id" element={<PermissionGate permission="bill_view"><BillDetailPage /></PermissionGate>} />
        <Route path="bills/:id/edit" element={<PermissionGate permission="bill_edit"><BillFormPage /></PermissionGate>} />
        
        {/* Payments */}
        <Route path="payments" element={<PermissionGate permission="payment_view"><PaymentsPage /></PermissionGate>} />
        <Route path="payments/new" element={<PermissionGate permission="payment_create"><PaymentFormPage /></PermissionGate>} />
        <Route path="payments/:id" element={<PermissionGate permission="payment_view"><PaymentDetailPage /></PermissionGate>} />
        <Route path="payments/:id/edit" element={<PermissionGate permission="payment_edit"><PaymentFormPage /></PermissionGate>} />
        
        {/* Expenses */}
        <Route path="expenses" element={<PermissionGate permission="expense_view"><ExpensesPage /></PermissionGate>} />
        <Route path="expenses/new" element={<PermissionGate permission="expense_create"><ExpenseFormPage /></PermissionGate>} />
        <Route path="expenses/:id" element={<PermissionGate permission="expense_view"><ExpenseDetailPage /></PermissionGate>} />
        <Route path="expenses/:id/edit" element={<PermissionGate permission="expense_create"><ExpenseFormPage /></PermissionGate>} />
        
        {/* Receipts */}
        <Route path="receipts" element={<PermissionGate permission="receipt_view"><ReceiptsPage /></PermissionGate>} />
        <Route path="receipts/new" element={<PermissionGate permission="receipt_create"><ReceiptFormPage /></PermissionGate>} />
        <Route path="receipts/:id/edit" element={<PermissionGate permission="receipt_edit"><ReceiptFormPage /></PermissionGate>} />
        <Route path="receipts/:id" element={<PermissionGate permission="receipt_view"><ReceiptDetailPage /></PermissionGate>} />
        <Route path="inventory/vehicle-fuel" element={<PermissionGate permission="challan_view"><VehicleFuelPage /></PermissionGate>} />
        
        {/* Checking */}
        <Route path="checking" element={<PermissionGate permission="checking_view"><CheckingPage /></PermissionGate>} />
        
        {/* Ledgers */}
        <Route path="ledgers" element={<PermissionGate permission="ledger_view"><LedgersPage /></PermissionGate>} />
        
        {/* Reports */}
        <Route path="reports" element={<PermissionGate permission="report_view"><SimpleReportsPage /></PermissionGate>} />
        <Route path="reports/hub" element={<PermissionGate permission="report_view"><ReportsHubPage /></PermissionGate>} />
        <Route path="reports/advanced" element={<PermissionGate permission="report_view"><ReportsCenterPage /></PermissionGate>} />
        <Route path="reports/expenses" element={<PermissionGate permission="report_view"><ExpenseReportsPage /></PermissionGate>} />
        <Route path="reports/inventory" element={<PermissionGate permission="report_view"><InventoryReportsNewPage /></PermissionGate>} />
        <Route path="reports/detailed" element={<PermissionGate permission="report_view"><DetailedReportsPage /></PermissionGate>} />
        <Route path="reports/site-transfers" element={<PermissionGate permission="report_view"><SiteTransferReportsPage /></PermissionGate>} />
        <Route path="reports/old" element={<PermissionGate permission="report_view"><ReportsPage /></PermissionGate>} />
        <Route path="reports/loan-interest" element={<PermissionGate permission="reports.loan_interest.view"><SourceReportsPage kind="loan-interest" /></PermissionGate>} />
        <Route path="reports/bank-book" element={<PermissionGate permission="reports.bank_book.view"><SourceReportsPage kind="bank-book" /></PermissionGate>} />
        <Route path="reports/site-cost" element={<PermissionGate permission="reports.site_cost.view"><SourceReportsPage kind="site-cost" /></PermissionGate>} />
        
        {/* Site Transfers */}
        <Route path="site-transfers" element={<SiteTransfersPage />} />
        <Route path="site-transfers/new" element={<SiteTransferFormPage />} />
        <Route path="site-transfers/kpi" element={<SiteTransferKPIPage />} />
        <Route path="site-transfers/:id" element={<SiteTransferDetailPage />} />
        
        {/* Outstanding */}
        <Route path="outstanding/payables" element={<PermissionGate permission="report_view"><OutstandingPayablesPage /></PermissionGate>} />
        <Route path="outstanding/receivables" element={<PermissionGate permission="report_view"><OutstandingReceivablesPage /></PermissionGate>} />
        
        {/* Roznamcha */}
        <Route path="roznamcha/wallets" element={<WalletSetupPage />} />
        <Route path="roznamcha/ledger/:walletId" element={<RoznamchaLedgerPage />} />
        <Route path="roznamcha/transfer" element={<RoznamchaTransferPage />} />
        <Route path="roznamcha/expenses" element={<RoznamchaExpenseReviewPage />} />
        <Route path="reports/roznamcha" element={<PermissionGate permission="report_view"><RoznamchaReportsPage /></PermissionGate>} />
        <Route path="reports/cash-day-book" element={<PermissionGate permission="reports.cash_day_book.view"><CashDayBookPage /></PermissionGate>} />
        {/* Insight */}
        <Route path="insights/material-rates" element={<PermissionGate permission="report_view"><MaterialRatesPage /></PermissionGate>} />
        <Route path="insights/low-stock" element={<PermissionGate permission="report_view"><LowStockPage /></PermissionGate>} />
        <Route path="insights/stock-table" element={<PermissionGate permission="report_view"><StockTablePage /></PermissionGate>} />
        
        {/* P2 */}
        <Route path="p2" element={<P2DashboardPage />} />
        <Route path="p2/new" element={<P2DealFormPage />} />
        <Route path="p2/:dealId" element={<P2DealDetailPage />} />
        
        {/* FD & BG */}
        <Route path="fd" element={<FDPage />} />
        <Route path="bg" element={<BGPage />} />
        <Route path="reports/fd-bg" element={<PermissionGate permission="report_view"><FDBGReportsPage /></PermissionGate>} />
        <Route path="reports/p2" element={<PermissionGate permission="report_view"><P2ReportsPage /></PermissionGate>} />
        
        {/* Salary */}
        <Route path="salary" element={<SalaryHomePage />} />
        <Route path="salary/staff" element={<StaffMasterPage />} />
        <Route path="salary/haazri" element={<SalaryHaazriPage />} />
        <Route path="salary/bank-file" element={<SalaryBankFilePage />} />
        <Route path="salary/send" element={<SalarySlipSendPage />} />
        <Route path="salary/payroll" element={<PayrollRunPage />} />
        <Route path="salary/slips" element={<SalarySlipsPage />} />
        <Route path="salary/payments" element={<SalaryPaymentsPage />} />
        <Route path="salary/ledger" element={<StaffLedgerPage />} />
        <Route path="salary/reports" element={<SalaryReportsPage />} />
        <Route path="other-income" element={<OtherIncomePage />} />
        <Route path="tax-office" element={<PermissionGate permission="receipt_view"><TaxOfficePage /></PermissionGate>} />
        <Route path="other-expenses" element={<OtherExpensesPage />} />
        <Route path="company-report" element={<CompanyReportPage />} />
        <Route path="budget" element={<BudgetPage />} />
        <Route path="market-rates" element={<MarketRatesPage />} />
        
        {/* Loans & Advances */}
        <Route path="loans" element={<PermissionGate permission="loan_view"><LoansPage /></PermissionGate>} />
        <Route path="loans/statements" element={<PermissionGate permission="loan_view"><MonthlyLenderStatementsPage /></PermissionGate>} />
        <Route path="advances" element={<PermissionGate permission="advance_view"><StaffAdvancesPage /></PermissionGate>} />
        <Route path="audit-trail" element={<PermissionGate permission="audit_view"><AuditTrailPage /></PermissionGate>} />
        <Route path="employee-tracking" element={<EmployeeTrackingPage />} />
        <Route path="drive" element={<DrivePage />} />
        <Route path="owner-alerts" element={<OwnerAlertsPage />} />
        <Route path="universal-report" element={<UniversalReportPage />} />
        {/* Dues & Advance Book: gated by reports.dues_advance_book.* in pagePolicies */}
        <Route path="dues-advance-book" element={<DuesBookPage />} />
        {/* PC (govt officers): pages are gated by finance.pc.* in pagePolicies */}
        <Route path="pc" element={<PcPage />} />
        <Route path="labour-register" element={<LabourRegisterPage />} />
        <Route path="trip-register" element={<TripRegisterPage />} />
        <Route path="kiraya-register" element={<KirayaRegisterPage />} />
        <Route path="fee-register" element={<FeeRegisterPage />} />
        <Route path="govt-demand" element={<GovtDemandPage />} />
        <Route path="labour-register/subcontract-report" element={<SubcontractReportPage />} />
        <Route path="pc/new" element={<PcFormPage />} />
        <Route path="pc/officers" element={<PcOfficersPage />} />
        <Route path="pc/reports" element={<PcReportsPage />} />
        <Route path="pc/:id/edit" element={<PcFormPage />} />
        {/* Audit (CA): gated by finance.audit_book.* in pagePolicies */}
        <Route path="audit-book" element={<AuditBookPage />} />
        <Route path="reports/tds-register" element={<TdsRegisterPage />} />
        <Route path="category-kharch-report" element={<CategoryKharchReportPage />} />
        
        {/* Inventory */}
        <Route path="inventory" element={<InventoryDashboardPage />} />
        <Route path="inventory/stock" element={<InventoryStockPage />} />
        <Route path="inventory/ledger" element={<StockLedgerPage />} />
        <Route path="inventory/ledger/:itemId" element={<StockLedgerPage />} />
        <Route path="inventory/reports" element={<InventoryReportsPage />} />
        <Route path="inventory/grn/new" element={<GRNFormPage />} />
        <Route path="inventory/consumption/new" element={<ConsumptionFormPage />} />
        <Route path="inventory/consumptions/:id/return" element={<ConsumptionDetailPage />} />
        <Route path="inventory/entries/:id/edit" element={<PermissionGate permission="challan_edit"><StockEntryEditPage /></PermissionGate>} />
        <Route path="inventory/transfer/new" element={<TransferFormPage />} />
        <Route path="inventory/adjustment/new" element={<AdjustmentFormPage />} />
        <Route path="inventory/stock-count" element={<StockCountPage />} />
        
        {/* Settings */}
        <Route path="admin/access-control" element={<AccessControlPage />} />
        <Route path="admin/audit-logs" element={<GlobalAuditPage />} />
        <Route path="admin/company-reset" element={<CompanyResetPage />} />
        <Route path="settings/projects" element={<PermissionGate permission="master_project"><ProjectsSitesPage /></PermissionGate>} />
        <Route path="settings/sites" element={<PermissionGate permission="master_site"><ProjectsSitesPage /></PermissionGate>} />
        <Route path="settings/inactive-sites" element={<InactiveSitesPage />} />
        <Route path="settings/android-app" element={<AndroidAppPage />} />
        <Route path="settings/client-portal" element={<ClientPortalPage />} />
        <Route path="settings/security" element={<SecurityPage />} />
        <Route path="settings/account" element={<AccountPage />} />
        <Route path="settings/parties" element={<PermissionGate permission="master_party"><PartiesPage /></PermissionGate>} />
        <Route path="settings/items" element={<PermissionGate permission="master_item"><ItemsPage /></PermissionGate>} />
        <Route path="settings/banks" element={<PermissionGate permission="master_bank"><BanksPage /></PermissionGate>} />
        <Route path="settings/opening-balances" element={<PermissionGate permission="masters.opening_balance.view"><OpeningBalancesPage /></PermissionGate>} />
        <Route path="settings/users" element={<PermissionGate permission="user_manage"><UsersPage /></PermissionGate>} />
        <Route path="settings/designations" element={<PermissionGate permission="designation_manage"><DesignationsPage /></PermissionGate>} />
        <Route path="settings/masters" element={<PermissionGate permission="master_item"><MastersPage /></PermissionGate>} />
        <Route path="settings/backups" element={<BackupPage />} />
        <Route path="settings/storage" element={<StorageUsagePage />} />
        <Route path="settings/seed-center" element={<SeedCenterPage />} />
        <Route path="settings/ci-pipeline" element={<CIDashboardPage />} />
        <Route path="work-programme" element={<WP_OverviewPage />} />
        <Route path="work-programme/matrix/:siteId" element={<WP_MatrixPage />} />
        <Route path="work-programme/stage/:stageId" element={<WP_StageDetailPage />} />
        <Route path="work-programme/boq/:siteId" element={<WP_BOQPage />} />
        <Route path="work-programme/materials/:siteId" element={<WP_MaterialPlanningPage />} />
        <Route path="work-programme/reports" element={<WP_ReportsPage />} />
        <Route path="work-programme/reports/real-stock-status" element={<RealStockStatusPage />} />
        <Route path="work-programme/approvals" element={<WP_ApprovalsPage />} />
        <Route path="work-programme/templates" element={<WP_TemplatePage />} />
      </Route>
      
      {/* Catch all */}
      <Route path="*" element={<UnknownRoutePage />} />
    </Routes>
    </Suspense>
  );
}

// Emergency Lock: a closed company shows a plain white page and nothing else (no logo, no words, no toast).
const BlankGate = ({ children }) => (useAuth().blank
  ? <div data-testid="blank-screen" style={{ position: 'fixed', inset: 0, background: '#fff' }} />
  : children);

function App() {
  useEffect(() => {
    const onUnhandled = (e) => console.error('UNHANDLED_REJECTION', e.reason);
    const onError = (e) => console.error('WINDOW_ERROR', e.error || e.message);
    window.addEventListener('unhandledrejection', onUnhandled);
    window.addEventListener('error', onError);
    return () => {
      window.removeEventListener('unhandledrejection', onUnhandled);
      window.removeEventListener('error', onError);
    };
  }, []);

  return (
    <ErrorBoundary>
    <BrowserRouter>
      <AuthProvider>
        <BlankGate>
        <AppRoutes />
        <Toaster 
          position="bottom-right"
          offset={{ bottom: '96px', right: '24px' }}
          mobileOffset={{ bottom: '88px', left: '16px', right: '16px' }}
          toastOptions={{
            style: {
              background: 'white',
              border: '1px solid #e2e8f0',
              borderRadius: '16px',
              padding: '16px',
            },
          }}
        />
        {DEBUG_SCROLL && <Suspense fallback={null}><ScrollDebugBanner /></Suspense>}
        </BlankGate>
      </AuthProvider>
    </BrowserRouter>
    </ErrorBoundary>
  );
}

export default App;
