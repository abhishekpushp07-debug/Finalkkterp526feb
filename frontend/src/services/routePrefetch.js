// Warm the code of the most-used screens once the app is idle, so the first tap opens instantly.
// Same import() targets as App.js lazy routes, so webpack reuses the same chunks (no double download).
const COMMON = [
  () => import('../pages/BillsPage'), () => import('../pages/PaymentsPage'), () => import('../pages/ChallansPage'),
  () => import('../pages/BillFormPage'), () => import('../pages/PaymentFormPage'), () => import('../pages/ChallanFormPage'),
  () => import('../pages/CompanyReportPage'), () => import('../pages/SimpleReportsPage'), () => import('../pages/LedgersPage'),
  () => import('../pages/ExpensesPage'), () => import('../pages/CheckingPage'), () => import('../pages/ReceiptsPage'),
  () => import(/* webpackChunkName: "dashboard" */ '../pages/DashboardPage'),
];

let started = false;
export function prefetchCommonRoutes() {
  if (started || typeof window === 'undefined') return;
  const connection = navigator.connection || {};
  if (connection.saveData || /^(slow-2g|2g|3g)$/.test(connection.effectiveType || '')) return;
  started = true;
  const idle = window.requestIdleCallback || (cb => setTimeout(cb, 1500));
  const next = i => i < COMMON.length && idle(() => COMMON[i]().catch(() => {}).finally(() => next(i + 1)), { timeout: 4000 });
  setTimeout(() => next(0), 2500);
}
