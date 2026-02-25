import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { SiteProvider } from './context/SiteContext';
import { Toaster } from './components/ui/sonner';

// Pages
import LoginPage from './pages/LoginPage';
import CompanySignupPage from './pages/CompanySignupPage';
import EmployeeSignupPage from './pages/EmployeeSignupPage';
import DashboardPage from './pages/DashboardPage';
import ChallansPage from './pages/ChallansPage';
import ChallanFormPage from './pages/ChallanFormPage';
import BillsPage from './pages/BillsPage';
import BillFormPage from './pages/BillFormPage';
import PaymentsPage from './pages/PaymentsPage';
import PaymentFormPage from './pages/PaymentFormPage';
import PaymentDetailPage from './pages/PaymentDetailPage';
import ExpensesPage from './pages/ExpensesPage';
import ExpenseFormPage from './pages/ExpenseFormPage';
import ExpenseDetailPage from './pages/ExpenseDetailPage';
import ReceiptsPage from './pages/ReceiptsPage';
import ReceiptFormPage from './pages/ReceiptFormPage';
import CheckingPage from './pages/CheckingPage';
import LedgersPage from './pages/LedgersPage';
import ReportsPage from './pages/ReportsPage';
import ChallanDetailPage from './pages/ChallanDetailPage';
import BillDetailPage from './pages/BillDetailPage';
import UsersPage from './pages/UsersPage';
import PartiesPage from './pages/PartiesPage';
import ProjectsSitesPage from './pages/ProjectsSitesPage';
import ItemsPage from './pages/ItemsPage';
import BanksPage from './pages/BanksPage';
import DesignationsPage from './pages/DesignationsPage';
import LoansPage from './pages/LoansPage';
import StaffAdvancesPage from './pages/StaffAdvancesPage';
import AuditTrailPage from './pages/AuditTrailPage';
import MastersPage from './pages/MastersPage';
import MappingsPage from './pages/MappingsPage';
import InventoryDashboardPage from './pages/InventoryDashboardPage';
import InventoryStockPage from './pages/InventoryStockPage';
import StockLedgerPage from './pages/StockLedgerPage';
import InventoryReportsPage from './pages/InventoryReportsPage';
import GRNFormPage from './pages/GRNFormPage';
import ConsumptionFormPage from './pages/ConsumptionFormPage';
import TransferFormPage from './pages/TransferFormPage';
import AdjustmentFormPage from './pages/AdjustmentFormPage';
import ReportsCenterPage from './pages/ReportsCenterPage';
import SimpleReportsPage from './pages/SimpleReportsPage';
import ExpenseReportsPage from './pages/ExpenseReportsPage';
import InventoryReportsNewPage from './pages/InventoryReportsNewPage';
import ReportsHubPage from './pages/ReportsHubPage';
import DetailedReportsPage from './pages/DetailedReportsPage';
import StockCountPage from './pages/StockCountPage';
import SiteTransfersPage from './pages/SiteTransfersPage';
import SiteTransferFormPage from './pages/SiteTransferFormPage';
import SiteTransferDetailPage from './pages/SiteTransferDetailPage';
import OutstandingPayablesPage from './pages/OutstandingPayablesPage';
import OutstandingReceivablesPage from './pages/OutstandingReceivablesPage';
import SiteTransferReportsPage from './pages/SiteTransferReportsPage';
import SiteTransferKPIPage from './pages/SiteTransferKPIPage';
import WalletSetupPage from './pages/WalletSetupPage';
import RoznamchaLedgerPage from './pages/RoznamchaLedgerPage';
import RoznamchaTransferPage from './pages/RoznamchaTransferPage';
import RoznamchaExpenseReviewPage from './pages/RoznamchaExpenseReviewPage';
import RoznamchaReportsPage from './pages/RoznamchaReportsPage';
import P2DashboardPage from './pages/P2DashboardPage';
import P2DealFormPage from './pages/P2DealFormPage';
import P2DealDetailPage from './pages/P2DealDetailPage';
import FDPage from './pages/FDPage';
import BGPage from './pages/BGPage';
import FDBGReportsPage from './pages/FDBGReportsPage';
import P2ReportsPage from './pages/P2ReportsPage';
import SalaryEntryPage from './pages/SalaryEntryPage';
import { SalaryHomePage, StaffMasterPage, PayrollRunPage, SalarySlipsPage, StaffLedgerPage, SalaryReportsPage, SalaryPaymentsPage } from './pages/SalaryModulePage';
import BackupPage from './pages/BackupPage';
import OtherIncomePage from './pages/OtherIncomePage';
import OtherExpensesPage from './pages/OtherExpensesPage';
import CompanyReportPage from './pages/CompanyReportPage';
import BudgetPage from './pages/BudgetPage';
import MarketRatesPage from './pages/MarketRatesPage';
import WP_OverviewPage from './pages/WP_OverviewPage';
import WP_MatrixPage from './pages/WP_MatrixPage';
import WP_StageDetailPage from './pages/WP_StageDetailPage';
import WP_BOQPage from './pages/WP_BOQPage';
import WP_MaterialPlanningPage from './pages/WP_MaterialPlanningPage';
import WP_ReconciliationPage from './pages/WP_ReconciliationPage';
import WP_ReportsPage from './pages/WP_ReportsPage';
import RealStockStatusPage from './pages/RealStockStatusPage';
import WP_ApprovalsPage from './pages/WP_ApprovalsPage';
import WP_TemplatePage from './pages/WP_TemplatePage';

// Layout & Components
import Layout from './components/Layout';
import { PermissionGate } from './components/PermissionGate';

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();
  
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
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  
  return children;
};

// Public Route (redirect if authenticated)
const PublicRoute = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-50 via-sky-50/30 to-pink-50/20">
        <div className="animate-spin w-12 h-12 border-4 border-sky-500 border-t-transparent rounded-full" />
      </div>
    );
  }
  
  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }
  
  return children;
};

// Placeholder pages for modules not yet fully implemented
const PlaceholderPage = ({ title, description }) => (
  <div className="glass-card p-8 text-center animate-slide-in">
    <h1 className="text-2xl font-bold text-slate-800 mb-2">{title}</h1>
    <p className="text-slate-500">{description}</p>
  </div>
);

function AppRoutes() {
  return (
    <Routes>
      {/* Public Routes */}
      <Route path="/login" element={<PublicRoute><LoginPage /></PublicRoute>} />
      <Route path="/signup/company" element={<PublicRoute><CompanySignupPage /></PublicRoute>} />
      <Route path="/signup/employee" element={<PublicRoute><EmployeeSignupPage /></PublicRoute>} />
      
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
        <Route path="bills/new" element={<PermissionGate permission="bill_create"><BillFormPage /></PermissionGate>} />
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
        <Route path="salary/payroll" element={<PayrollRunPage />} />
        <Route path="salary/slips" element={<SalarySlipsPage />} />
        <Route path="salary/payments" element={<SalaryPaymentsPage />} />
        <Route path="salary/ledger" element={<StaffLedgerPage />} />
        <Route path="salary/reports" element={<SalaryReportsPage />} />
        <Route path="salary/old" element={<SalaryEntryPage />} />
        <Route path="other-income" element={<OtherIncomePage />} />
        <Route path="other-expenses" element={<OtherExpensesPage />} />
        <Route path="company-report" element={<CompanyReportPage />} />
        <Route path="budget" element={<BudgetPage />} />
        <Route path="market-rates" element={<MarketRatesPage />} />
        
        {/* Loans & Advances */}
        <Route path="loans" element={<PermissionGate permission="loan_manage"><LoansPage /></PermissionGate>} />
        <Route path="advances" element={<PermissionGate permission="advance_create"><StaffAdvancesPage /></PermissionGate>} />
        <Route path="audit-trail" element={<PermissionGate permission="audit_view"><AuditTrailPage /></PermissionGate>} />
        
        {/* Inventory */}
        <Route path="inventory" element={<InventoryDashboardPage />} />
        <Route path="inventory/stock" element={<InventoryStockPage />} />
        <Route path="inventory/ledger" element={<StockLedgerPage />} />
        <Route path="inventory/ledger/:itemId" element={<StockLedgerPage />} />
        <Route path="inventory/reports" element={<InventoryReportsPage />} />
        <Route path="inventory/grn/new" element={<GRNFormPage />} />
        <Route path="inventory/consumption/new" element={<ConsumptionFormPage />} />
        <Route path="inventory/transfer/new" element={<TransferFormPage />} />
        <Route path="inventory/adjustment/new" element={<AdjustmentFormPage />} />
        <Route path="inventory/stock-count" element={<StockCountPage />} />
        
        {/* Settings */}
        <Route path="settings/projects" element={<PermissionGate permission="master_project"><ProjectsSitesPage /></PermissionGate>} />
        <Route path="settings/sites" element={<PermissionGate permission="master_site"><ProjectsSitesPage /></PermissionGate>} />
        <Route path="settings/parties" element={<PermissionGate permission="master_party"><PartiesPage /></PermissionGate>} />
        <Route path="settings/items" element={<PermissionGate permission="master_item"><ItemsPage /></PermissionGate>} />
        <Route path="settings/banks" element={<PermissionGate permission="master_bank"><BanksPage /></PermissionGate>} />
        <Route path="settings/users" element={<PermissionGate permission="user_manage"><UsersPage /></PermissionGate>} />
        <Route path="settings/designations" element={<PermissionGate permission="designation_manage"><DesignationsPage /></PermissionGate>} />
        <Route path="settings/masters" element={<PermissionGate permission="master_item"><MastersPage /></PermissionGate>} />
        <Route path="settings/mappings" element={<PermissionGate permission="master_item"><MappingsPage /></PermissionGate>} />
        <Route path="settings/backups" element={<BackupPage />} />
        <Route path="work-programme" element={<WP_OverviewPage />} />
        <Route path="work-programme/matrix/:siteId" element={<WP_MatrixPage />} />
        <Route path="work-programme/stage/:stageId" element={<WP_StageDetailPage />} />
        <Route path="work-programme/boq/:siteId" element={<WP_BOQPage />} />
        <Route path="work-programme/materials/:siteId" element={<WP_MaterialPlanningPage />} />
        <Route path="work-programme/reconciliation/:siteId" element={<WP_ReconciliationPage />} />
        <Route path="work-programme/reports" element={<WP_ReportsPage />} />
        <Route path="work-programme/reports/real-stock-status" element={<RealStockStatusPage />} />
        <Route path="work-programme/approvals" element={<WP_ApprovalsPage />} />
        <Route path="work-programme/templates" element={<WP_TemplatePage />} />
      </Route>
      
      {/* Catch all */}
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
        <Toaster 
          position="top-right"
          toastOptions={{
            style: {
              background: 'white',
              border: '1px solid #e2e8f0',
              borderRadius: '16px',
              padding: '16px',
            },
          }}
        />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
