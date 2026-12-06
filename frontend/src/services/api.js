import axios from 'axios';
import { managedRequest, createCancelGroup, cancelGroup, debounce, getQueueStats } from './requestManager';
import { BACKEND_URL } from './backendUrl';
import { installBusyReadRetry } from './busyReadRetry';
import { signalMasterSaved } from './masterSignal';
const API = `${BACKEND_URL}/api`;

// ── Managed axios instance (TASK A: max 4 concurrent, queue, priority) ──
// Raw instance for direct calls — interceptors handle auth token
const rawAxios = axios.create();

// Auth token interceptor
rawAxios.interceptors.request.use((config) => {
  // Skip auth header for refresh calls
  if (config.url?.includes('/auth/refresh')) return config;
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ── Single-flight token refresh (prevents infinite 401 loops) ────────────
let _isRefreshing = false;
let _refreshQueue = [];

function _clearAuth() {
  localStorage.removeItem('token');
}

installBusyReadRetry(rawAxios);
rawAxios.interceptors.response.use(
  signalMasterSaved,
  async (error) => {
    if (error.response?.status === 403) window.dispatchEvent(new Event('access-permissions-changed'));
    const original = error.config;
    if (!original) return Promise.reject(error);

    const status = error.response?.status;
    if (status !== 401) return Promise.reject(error);

    // Already retried once → logout, stop loop
    if (original.__retry) {
      _clearAuth();
      window.location.href = '/login';
      return Promise.reject(error);
    }
    original.__retry = true;

    // Queue concurrent 401s behind the single refresh flight
    if (_isRefreshing) {
      return new Promise((resolve, reject) => {
        _refreshQueue.push((token) => {
          if (!token) return reject(error);
          original.headers.Authorization = `Bearer ${token}`;
          resolve(rawAxios(original));
        });
      });
    }

    _isRefreshing = true;
    try {
      const res = await axios.post(`${API}/auth/refresh`, {}, {
        timeout: 15000,
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      });
      const newToken = res.data?.token;
      if (!newToken) throw new Error('refresh: no token in response');
      localStorage.setItem('token', newToken);
      _refreshQueue.forEach((cb) => cb(newToken));
      _refreshQueue = [];
      original.headers.Authorization = `Bearer ${newToken}`;
      return rawAxios(original);
    } catch (e) {
      _refreshQueue.forEach((cb) => cb(null));
      _refreshQueue = [];
      _clearAuth();
      window.location.href = '/login';
      return Promise.reject(e);
    } finally {
      _isRefreshing = false;
    }
  }
);

// Managed wrapper — all calls go through concurrency limiter + dedupe
// GET requests auto-tagged with 'page' cancel group for route-change abort
const api = {
  get: (url, config = {}) => managedRequest(rawAxios, { ...config, method: 'get', url, _cancelGroup: config._cancelGroup || 'page' }),
  post: (url, data, config = {}) => managedRequest(rawAxios, { ...config, method: 'post', url, data }),
  put: (url, data, config = {}) => managedRequest(rawAxios, { ...config, method: 'put', url, data }),
  delete: (url, config = {}) => managedRequest(rawAxios, { ...config, method: 'delete', url }),
  patch: (url, data, config = {}) => managedRequest(rawAxios, { ...config, method: 'patch', url, data }),
};

// Re-export cancel utilities for route/filter change cancellation
export { createCancelGroup, cancelGroup, debounce, getQueueStats };
export { getLogRing, resetLogRing } from './requestManager';

// Auth API
export const authAPI = {
  signupCompany: (data) => api.post(`${API}/auth/signup/company`, data),
  signupEmployee: (data) => api.post(`${API}/auth/signup/employee`, data),
  login: (data) => api.post(`${API}/auth/login`, data),
  getMe: () => api.get(`${API}/auth/me`),
};

// User API
export const userAPI = {
  getPendingUsers: () => api.get(`${API}/users/pending`),
  getUsers: (status) => api.get(`${API}/users`, { params: { status } }),
  approveUser: (data) => api.post(`${API}/users/approve`, data),
  rejectUser: (userId) => api.post(`${API}/users/${userId}/reject`),
  updateUser: (userId, data) => api.put(`${API}/users/${userId}`, data),
};

// Designation API
export const designationAPI = {
  getDesignations: () => api.get(`${API}/designations`),
  createDesignation: (data) => api.post(`${API}/designations`, data),
  updateDesignation: (id, data) => api.put(`${API}/designations/${id}`, data),
  getPermissions: () => api.get(`${API}/permissions`),
};

// Project API
export const projectAPI = {
  getProjects: () => api.get(`${API}/projects`),
  createProject: (data) => api.post(`${API}/projects`, data),
  updateProject: (id, data) => api.put(`${API}/projects/${id}`, data),
};

// Site API
export const siteAPI = {
  getSites: (params) => api.get(`${API}/sites`, { params: params || {} }),
  createSite: (data) => api.post(`${API}/sites`, data),
  updateSite: (id, data) => api.put(`${API}/sites/${id}`, data),
};

// Party API
export const partyAPI = {
  getParties: (partyType, search, { limit = 50, cursor, sort_by, sort_dir, client_company_id } = {}) => api.get(`${API}/parties`, { params: { party_type: partyType, search, limit, cursor, sort_by, sort_dir, client_company_id } }),
  getParty: (id) => api.get(`${API}/parties/${id}`),
  createParty: (data) => api.post(`${API}/parties`, data),
  updateParty: (id, data) => api.put(`${API}/parties/${id}`, data),
  getBankAccounts: (id) => api.get(`${API}/parties/${id}/bank-accounts`),
  addBankAccount: (id, data) => api.post(`${API}/parties/${id}/bank-accounts`, data),
};

export const partyTypeAPI = {
  list: () => api.get(`${BACKEND_URL}/api/party-types`),
  create: (data) => api.post(`${BACKEND_URL}/api/party-types`, data),
  update: (id, data) => api.put(`${BACKEND_URL}/api/party-types/${id}`, data),
};

// Bill Type API — FIX A015: Dynamic bill types
export const billTypeAPI = {
  list: () => api.get(`${BACKEND_URL}/api/bill-types`),
  create: (data) => api.post(`${BACKEND_URL}/api/bill-types`, data),
  update: (id, data) => api.put(`${BACKEND_URL}/api/bill-types/${id}`, data),
};

// Payment Type API — FIX CM-C002: Dynamic payment types
export const paymentTypeAPI = {
  list: () => api.get(`${BACKEND_URL}/api/payment-types`),
  create: (data) => api.post(`${BACKEND_URL}/api/payment-types`, data),
  update: (id, data) => api.put(`${BACKEND_URL}/api/payment-types/${id}`, data),
};

// Item API
export const itemAPI = {
  getItems: (categoryId, search, { limit = 50, cursor, sort_by, sort_dir } = {}) => api.get(`${API}/items`, { params: { category_id: categoryId, search, limit, cursor, sort_by, sort_dir } }),
  createItem: (data) => api.post(`${API}/items`, data),
  updateItem: (id, data) => api.put(`${API}/items/${id}`, data),
};

// Bank Account API
export const bankAPI = {
  getBankAccounts: () => api.get(`${API}/bank-accounts`),
  createBankAccount: (data) => api.post(`${API}/bank-accounts`, data),
  updateBankAccount: (id, data) => api.put(`${API}/bank-accounts/${id}`, data),
};

// Challan API
export const challanAPI = {
  getChallans: (params) => api.get(`${API}/challans`, { params }),
  getChallan: (id) => api.get(`${API}/challans/${id}`),
  createChallan: (data) => api.post(`${API}/challans`, data),
  updateChallan: (id, data) => api.put(`${API}/challans/${id}`, data),
  approveChallan: (id) => api.post(`${API}/challans/${id}/approve`),
  convertToBill: (id, dates) => api.post(`${API}/challans/${id}/convert-to-bill`, dates),
};

// Bill API
export const rejectedAPI = {
  counts: () => api.get(`${API}/rejected-counts`),
  rows: (module) => api.get(`${API}/rejected-counts/${encodeURIComponent(module)}`),
};

export const billAPI = {
  getBills: (params) => api.get(`${API}/bills`, { params }),
  getBill: (id) => api.get(`${API}/bills/${id}`),
  getSourceChallan: (id) => api.get(`${API}/bills/${id}/source-challan`),
  createBill: (data) => api.post(`${API}/bills`, data),
  updateBill: (id, data) => api.put(`${API}/bills/${id}`, data),
};

// One supplier invoice for many challans (any site): one bill per challan, grouped
export const invoiceGroupAPI = {
  openChallans: (params) => api.get(`${API}/bills/invoice-group/open-challans`, { params }),
  create: (data) => api.post(`${API}/bills/invoice-group/create`, data),
  get: (id) => api.get(`${API}/bills/invoice-group/${id}`),
};

// Payment API
export const paymentAPI = {
  getPayments: (params) => api.get(`${API}/payments`, { params }),
  getPayment: (id) => api.get(`${API}/payments/${id}`),
  createPayment: (data) => api.post(`${API}/payments`, data),
  updatePayment: (id, data) => api.put(`${API}/payments/${id}`, data),
};

// Expense API
export const expenseAPI = {
  getExpenses: (params) => api.get(`${API}/expenses`, { params }),
  getExpense: (id) => api.get(`${API}/expenses/${id}`),
  createExpense: (data) => api.post(`${API}/expenses`, data),
  updateExpense: (id, data) => api.put(`${API}/expenses/${id}`, data),
};

// Government Receipt API
export const receiptAPI = {
  getReceipt: (id) => api.get(`${API}/govt-receipts/${id}`),
  summary: (params) => api.get(`${API}/govt-receipts-summary`, { params }),
  position: (id, params) => api.get(`${API}/govt-receipts/${id}/position`, { params }),
  settle: (id, data) => api.post(`${API}/govt-receipts/${id}/settlements`, data),
  reverseEvent: (id, eventId, data) => api.post(`${API}/govt-receipts/${id}/events/${eventId}/reverse`, data),
  reverse: (id, data) => api.post(`${API}/govt-receipts/${id}/reverse`, data),
  getReceipts: (params) => api.get(`${API}/govt-receipts`, { params }),
  createReceipt: (data) => api.post(`${API}/govt-receipts`, data),
  updateReceipt: (id, data) => api.put(`${API}/govt-receipts/${id}`, data),
};

// Ledger API
export const ledgerAPI = {
  getSource: (type, id) => { const base = { bill: '/bills', payment: '/payments', challan: '/challans', opening: '/opening-balances', party: '/parties', loan: '/loans-v2', salary_slip: '/salary-v2/slips', staff_advance: '/staff-advances' }[type]; return base ? api.get(`${API}${base}/${encodeURIComponent(id)}`) : Promise.reject(new Error('Open the original source for these details')); },
  getPartyLedger: (partyId, params) => api.get(`${API}/ledgers/${partyId}`, { params }),
  exportExcel: (partyId, params) => api.get(`${API}/ledgers/${partyId}/export/excel`, { params, responseType: 'blob' }),
  exportPdf: (partyId, params) => api.get(`${API}/ledgers/${partyId}/export/pdf`, { params, responseType: 'blob' }),
};

// Reports API
export const reportsAPI = {
  getDuesSummary: (params) => api.get(`${API}/reports/dues-summary`, { params }),
  getBillRegister: (params) => api.get(`${API}/reports/bill-register`, { params }),
  getPaymentRegister: (params) => api.get(`${API}/reports/payment-register`, { params }),
  getExpenseRegister: (params) => api.get(`${API}/reports/expense-register`, { params }),
  getSiteProfit: (params) => api.get(`${API}/reports/site-profit`, { params }),
  getPartyOutstanding: (params) => api.get(`${API}/reports/party-outstanding`, { params }),
  getBankBook: (params) => api.get(`${API}/reports/bank-book`, { params }),
  getCheckingSummary: (params) => api.get(`${API}/reports/checking-summary`, { params }),
  getChallanRegister: (params) => api.get(`${API}/reports/challan-register`, { params }),
  exportExcel: (params) => api.get(`${API}/reports/export/excel`, { params, responseType: 'blob' }),
  exportPdf: (params) => api.get(`${API}/reports/export/pdf`, { params, responseType: 'blob' }),
};

// Checking API
export const checkingAPI = {
  getPendingEntries: (module, includeLegacy, search, newest) => api.get(`${API}/checking/pending`, { params: { module, include_legacy: includeLegacy || undefined, search: search || undefined, newest: newest || undefined, light: true } }),
  openEntry: (module, entryId, body) => api.post(`${API}/checking/${module}/${entryId}/open`, body || {}),
  verifyEntry: (module, entryId, data) => api.post(`${API}/checking/${module}/${entryId}/verify`, data),
  getAuditLog: (params) => api.get(`${API}/checking/audit`, { params }),
};

// Loan API
export const loanAPI = {
  // Legacy (old module)
  getLoans: (status) => api.get(`${API}/loans`, { params: { status } }),
  createLoan: (data) => api.post(`${API}/loans`, data),
  getInterestEntries: (loanId) => api.get(`${API}/loans/${loanId}/interest-entries`),
  createInterestEntry: (loanId, data) => api.post(`${API}/loans/${loanId}/interest-entries`, data),
  // New Loan Module v2
  getLenders: () => api.get(`${API}/loans-v2/lenders`),
  getLoansV2: (params) => api.get(`${API}/loans-v2`, { params }),
  createLoanV2: (data) => api.post(`${API}/loans-v2`, data),
  getLoanV2: (id, params) => api.get(`${API}/loans-v2/${id}`, { params }),
  position: (id, params) => api.get(`${API}/loans-v2/${id}/position`, { params }),
  history: (id, params) => api.get(`${API}/loans-v2/${id}/history`, { params }),
  refund: (id, data) => api.post(`${API}/loans-v2/${id}/interest-refunds`, data),
  reverse: (id, paymentId, data) => api.post(`${API}/loans-v2/${id}/payments/${paymentId}/reverse`, data),
  editPayment: (id, paymentId, data) => api.put(`${API}/loans-v2/${id}/payments/${paymentId}`, data),
  changeRate: (id, data) => api.post(`${API}/loans-v2/${id}/rate-changes`, data),
  close: (id, data) => api.post(`${API}/loans-v2/${id}/close`, data),
  refreshSchedule: (id) => api.post(`${API}/loans-v2/${id}/schedule/refresh`),
  updateLoanV2: (id, data) => api.put(`${API}/loans-v2/${id}`, data),
  getSchedule: (id, params) => api.get(`${API}/loans-v2/${id}/schedule`, { params }),
  overrideInterest: (loanId, schedId, data) => api.patch(`${API}/loans-v2/${loanId}/schedule/${schedId}`, data),
  addDisbursement: (id, data) => api.post(`${API}/loans-v2/${id}/disbursements`, data),
  getDisbursements: (id) => api.get(`${API}/loans-v2/${id}/disbursements`),
  addPayment: (id, data) => api.post(`${API}/loans-v2/${id}/payments`, data),
  getPayments: (id) => api.get(`${API}/loans-v2/${id}/payments`),
  getAudit: (id) => api.get(`${API}/loans-v2/${id}/audit`),
};

// Staff Advance API
export const advanceAPI = {
  getAdvances: (staffPartyId, status) => api.get(`${API}/staff-advances`, { params: { staff_party_id: staffPartyId, status } }),
  createAdvance: (data) => api.post(`${API}/staff-advances`, data),
  settleAdvance: (advanceId, data) => api.post(`${API}/staff-advances/${advanceId}/settle`, data),
};

// Attachment API
export const attachmentAPI = {
  addAttachment: (module, entityId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`${API}/${module}/${entityId}/attachments`, formData, { headers: { 'Content-Type': 'multipart/form-data' } });
  },
  removeAttachment: (module, entityId, filename) => api.delete(`${API}/${module}/${entityId}/attachments/${filename}`),
  getFileUrl: (path) => `${API}/files${path.replace('/uploads', '')}`,
};

// Inventory API
export const inventoryAPI = {
  getDashboard: (siteId) => api.get(`${API}/inventory/dashboard`, { params: { site_id: siteId } }),
  getStock: (params) => api.get(`${API}/inventory/stock`, { params }),
  getStockLedger: (itemId, params) => api.get(`${API}/inventory/stock-ledger/${itemId}`, { params }),
  createGRN: (data) => api.post(`${API}/inventory/grn`, data),
  createConsumption: (data) => api.post(`${API}/inventory/consumption`, data),
  createTransfer: (data) => api.post(`${API}/inventory/transfer`, data),
  getTransfers: (status) => api.get(`${API}/inventory/transfers`, { params: { status } }),
  approveTransfer: (id) => api.post(`${API}/inventory/transfer/${id}/approve`),
  createAdjustment: (data) => api.post(`${API}/inventory/adjustment`, data),
  getTransactions: (params) => api.get(`${API}/inventory/transactions`, { params }),
  getValuationReport: (siteId) => api.get(`${API}/inventory/reports/valuation`, { params: { site_id: siteId } }),
  getMovementReport: (params) => api.get(`${API}/inventory/reports/movement`, { params }),
  setReorderLevel: (stockId, minStock, reorderLevel) => api.put(`${API}/inventory/stock/${stockId}/reorder`, null, { params: { min_stock: minStock, reorder_level: reorderLevel } }),
};

// Audit API
export const auditAPI = {
  getLogs: (params) => api.get(`${API}/audit-logs`, { params }),
  list: (params) => api.get(`${API}/audit-logs`, { params }),
};

// Dashboard API
export const dashboardAPI = {
  getStats: () => api.get(`${API}/dashboard/stats`),
  getRecentActivity: (limit) => api.get(`${API}/dashboard/recent-activity`, { params: { limit } }),
  getAnalytics: () => api.get(`${API}/dashboard/analytics`),
  getKpiPack: (params) => api.get(`${API}/kpi/pack`, { params }),
};

// Upload API
export const uploadAPI = {
  upload: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`${API}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  }
};

// Masters API
const MASTERS_API = `${BACKEND_URL}/api/masters`;
export const mastersAPI = {
  // Units
  getUnits: (unitType) => api.get(`${MASTERS_API}/units`, { params: { unit_type: unitType } }),
  createUnit: (data) => api.post(`${MASTERS_API}/units`, data),
  // Item Categories
  getItemCategories: () => api.get(`${MASTERS_API}/item-categories`),
  createItemCategory: (data) => api.post(`${MASTERS_API}/item-categories`, data),
  // Expense Categories
  getExpenseCategories: () => api.get(`${MASTERS_API}/expense-categories`),
  // Vehicles
  getVehicles: () => api.get(`${MASTERS_API}/vehicles`),
  // Labour Categories
  getLabourCategories: () => api.get(`${MASTERS_API}/labour-categories`),
  // Equipment
  getEquipment: () => api.get(`${MASTERS_API}/equipment`),
  // HSN Codes
  getHSNCodes: (search) => api.get(`${MASTERS_API}/hsn-codes`, { params: { search } }),
  // Smart Selectors
  smartItemSearch: (search, params) => api.get(`${MASTERS_API}/smart/items`, { params: { search, ...params } }),
  smartSupplierSearch: (search, params) => api.get(`${MASTERS_API}/smart/suppliers`, { params: { search, ...params } }),
  smartPartySearch: (search, params) => api.get(`${MASTERS_API}/smart/parties`, { params: { search, ...params } }),
  smartVehicleSearch: (search, params) => api.get(`${MASTERS_API}/smart/vehicles`, { params: { search, ...params } }),
  getUnitsForItem: (itemId) => api.get(`${MASTERS_API}/smart/units-for-item/${itemId}`),
  getSuppliersForItem: (itemId, siteId) => api.get(`${MASTERS_API}/smart/suppliers-for-item/${itemId}`, { params: { site_id: siteId } }),
  getSmartRate: (itemId, supplierId) => api.get(`${MASTERS_API}/smart/rate`, { params: { item_id: itemId, supplier_id: supplierId } }),
};

// Site Transfer API
export const siteTransferAPI = {
  list: (params) => api.get(`${API}/site-transfers`, { params }),
  get: (id) => api.get(`${API}/site-transfers/${id}`),
  create: (data) => api.post(`${API}/site-transfers`, data),
  approve: (id) => api.post(`${API}/site-transfers/${id}/approve`),
  dispatch: (id) => api.post(`${API}/site-transfers/${id}/dispatch`),
  receive: (id) => api.post(`${API}/site-transfers/${id}/receive`),
  close: (id) => api.post(`${API}/site-transfers/${id}/close`),
};

// Site Transfer Reports API
export const siteTransferReportsAPI = {
  catalog: () => api.get(`${API}/site-transfer-reports/catalog`),
  summary: (params) => api.get(`${API}/site-transfer-reports/summary`, { params }),
  inTransit: (params) => api.get(`${API}/site-transfer-reports/in-transit`, { params }),
  bySource: (params) => api.get(`${API}/site-transfer-reports/by-source`, { params }),
  byDestination: (params) => api.get(`${API}/site-transfer-reports/by-destination`, { params }),
  byItem: (params) => api.get(`${API}/site-transfer-reports/by-item`, { params }),
  register: (params) => api.get(`${API}/site-transfer-reports/register`, { params }),
  valueImpact: (params) => api.get(`${API}/site-transfer-reports/value-impact`, { params }),
  warehouseMovement: (params) => api.get(`${API}/site-transfer-reports/warehouse-movement`, { params }),
  delayedReceipts: (params) => api.get(`${API}/site-transfer-reports/delayed-receipts`, { params }),
  exceptions: (params) => api.get(`${API}/site-transfer-reports/exceptions`, { params }),
};

// Outstanding API
export const outstandingAPI = {
  payables: (params) => api.get(`${API}/outstanding/payables`, { params }),
  receivables: (params) => api.get(`${API}/outstanding/receivables`, { params }),
  receivableEntries: (params) => api.get(`${API}/outstanding/receivable-entries`, { params }),
  createReceivableEntry: (data) => api.post(`${API}/outstanding/receivable-entries`, data),
  updateReceivableEntry: (id, data) => api.put(`${API}/outstanding/receivable-entries/${id}`, data),
};

// Salary API
export const salaryAPI = {
  getEntries: (params) => api.get(`${API}/salary/entries`, { params }),
  createEntry: (data) => api.post(`${API}/salary/entries`, data),
  getSiteResolution: (staffPartyId) => api.get(`${API}/salary/site-resolution/${staffPartyId}`),
};

// Saved Filters API
export const savedFiltersAPI = {
  list: (page) => api.get(`${API}/saved-filters`, { params: { page } }),
  create: (data) => api.post(`${API}/saved-filters`, data),
  remove: (id) => api.delete(`${API}/saved-filters/${id}`),
};

// Token Refresh
export const refreshToken = () => api.post(`${API}/auth/refresh`);

// Every rupee amount to the paisa (owner rule "Always perfect, no manipulation"); rates and quantities as entered.
const INR = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const formatCurrency = (amount) => { const n = Number(amount || 0); return INR.format(Number.isFinite(n) && Math.abs(n) >= 0.005 ? n : 0); };
export { formatRate, formatQty } from './reportMoney';

// Helper function to format date
export const formatDate = (dateStr) => {
  if (!dateStr) return '-';
  return new Date(dateStr).toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric'
  });
};

export default {
  authAPI, userAPI, designationAPI, projectAPI, siteAPI, partyAPI, partyTypeAPI, billTypeAPI, itemAPI, bankAPI,
  challanAPI, billAPI, paymentAPI, expenseAPI, receiptAPI, checkingAPI,
  loanAPI, advanceAPI, auditAPI, dashboardAPI, uploadAPI, ledgerAPI, reportsAPI, attachmentAPI,
  mastersAPI, inventoryAPI
};
