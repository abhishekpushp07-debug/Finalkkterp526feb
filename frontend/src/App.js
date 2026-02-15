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
import ExpensesPage from './pages/ExpensesPage';
import ExpenseFormPage from './pages/ExpenseFormPage';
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
        <Route path="payments/:id" element={<PaymentsPage />} />
        <Route path="payments/:id/edit" element={<PermissionGate permission="payment_edit"><PaymentFormPage /></PermissionGate>} />
        
        {/* Expenses */}
        <Route path="expenses" element={<PermissionGate permission="expense_view"><ExpensesPage /></PermissionGate>} />
        <Route path="expenses/new" element={<PermissionGate permission="expense_create"><ExpenseFormPage /></PermissionGate>} />
        <Route path="expenses/:id/edit" element={<PermissionGate permission="expense_create"><ExpenseFormPage /></PermissionGate>} />
        
        {/* Receipts */}
        <Route path="receipts" element={<ReceiptsPage />} />
        <Route path="receipts/new" element={<ReceiptFormPage />} />
        
        {/* Checking */}
        <Route path="checking" element={<CheckingPage />} />
        
        {/* Ledgers */}
        <Route path="ledgers" element={<LedgersPage />} />
        
        {/* Reports */}
        <Route path="reports" element={<ReportsPage />} />
        
        {/* Settings */}
        <Route path="settings/projects" element={<ProjectsSitesPage />} />
        <Route path="settings/sites" element={<ProjectsSitesPage />} />
        <Route path="settings/parties" element={<PartiesPage />} />
        <Route path="settings/items" element={<ItemsPage />} />
        <Route path="settings/banks" element={<BanksPage />} />
        <Route path="settings/users" element={<UsersPage />} />
        <Route path="settings/designations" element={<DesignationsPage />} />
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
