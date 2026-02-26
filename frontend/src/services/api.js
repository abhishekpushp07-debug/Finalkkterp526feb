import axios from 'axios';
import { managedRequest, createCancelGroup, cancelGroup, debounce, getQueueStats } from './requestManager';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// ── Managed axios instance (TASK A: max 4 concurrent, queue, priority) ──
// Raw instance for direct calls — interceptors handle auth token
const rawAxios = axios.create();

// Auth token interceptor
rawAxios.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Managed wrapper — all calls go through concurrency limiter + dedupe
const api = {
  get: (url, config = {}) => managedRequest(rawAxios, { ...config, method: 'get', url }),
  post: (url, data, config = {}) => managedRequest(rawAxios, { ...config, method: 'post', url, data }),
  put: (url, data, config = {}) => managedRequest(rawAxios, { ...config, method: 'put', url, data }),
  delete: (url, config = {}) => managedRequest(rawAxios, { ...config, method: 'delete', url }),
  patch: (url, data, config = {}) => managedRequest(rawAxios, { ...config, method: 'patch', url, data }),
};

// Re-export cancel utilities for route/filter change cancellation
export { createCancelGroup, cancelGroup, debounce, getQueueStats };

// Auth API
export const authAPI = {
  signupCompany: (data) => axios.post(`${API}/auth/signup/company`, data),
  signupEmployee: (data) => axios.post(`${API}/auth/signup/employee`, data),
  login: (data) => axios.post(`${API}/auth/login`, data),
  getMe: () => axios.get(`${API}/auth/me`),
};

// User API
export const userAPI = {
  getPendingUsers: () => axios.get(`${API}/users/pending`),
  getUsers: (status) => axios.get(`${API}/users`, { params: { status } }),
  approveUser: (data) => axios.post(`${API}/users/approve`, data),
  rejectUser: (userId) => axios.post(`${API}/users/${userId}/reject`),
  updateUser: (userId, data) => axios.put(`${API}/users/${userId}`, data),
};

// Designation API
export const designationAPI = {
  getDesignations: () => axios.get(`${API}/designations`),
  createDesignation: (data) => axios.post(`${API}/designations`, data),
  updateDesignation: (id, data) => axios.put(`${API}/designations/${id}`, data),
  getPermissions: () => axios.get(`${API}/permissions`),
};

// Project API
export const projectAPI = {
  getProjects: () => axios.get(`${API}/projects`),
  createProject: (data) => axios.post(`${API}/projects`, data),
  updateProject: (id, data) => axios.put(`${API}/projects/${id}`, data),
};

// Site API
export const siteAPI = {
  getSites: (projectId) => axios.get(`${API}/sites`, { params: { project_id: projectId } }),
  createSite: (data) => axios.post(`${API}/sites`, data),
  updateSite: (id, data) => axios.put(`${API}/sites/${id}`, data),
};

// Party API
export const partyAPI = {
  getParties: (partyType, search, { limit = 50, cursor, sort_by, sort_dir } = {}) => axios.get(`${API}/parties`, { params: { party_type: partyType, search, limit, cursor, sort_by, sort_dir } }),
  getParty: (id) => axios.get(`${API}/parties/${id}`),
  createParty: (data) => axios.post(`${API}/parties`, data),
  updateParty: (id, data) => axios.put(`${API}/parties/${id}`, data),
};

// Item API
export const itemAPI = {
  getItems: (category, search, { limit = 50, cursor, sort_by, sort_dir } = {}) => axios.get(`${API}/items`, { params: { category, search, limit, cursor, sort_by, sort_dir } }),
  createItem: (data) => axios.post(`${API}/items`, data),
  updateItem: (id, data) => axios.put(`${API}/items/${id}`, data),
};

// Bank Account API
export const bankAPI = {
  getBankAccounts: () => axios.get(`${API}/bank-accounts`),
  createBankAccount: (data) => axios.post(`${API}/bank-accounts`, data),
  updateBankAccount: (id, data) => axios.put(`${API}/bank-accounts/${id}`, data),
};

// Challan API
export const challanAPI = {
  getChallans: (params) => axios.get(`${API}/challans`, { params }),
  getChallan: (id) => axios.get(`${API}/challans/${id}`),
  createChallan: (data) => axios.post(`${API}/challans`, data),
  updateChallan: (id, data) => axios.put(`${API}/challans/${id}`, data),
  approveChallan: (id) => axios.post(`${API}/challans/${id}/approve`),
  convertToBill: (id) => axios.post(`${API}/challans/${id}/convert-to-bill`),
};

// Bill API
export const billAPI = {
  getBills: (params) => axios.get(`${API}/bills`, { params }),
  getBill: (id) => axios.get(`${API}/bills/${id}`),
  createBill: (data) => axios.post(`${API}/bills`, data),
  updateBill: (id, data) => axios.put(`${API}/bills/${id}`, data),
};

// Payment API
export const paymentAPI = {
  getPayments: (params) => axios.get(`${API}/payments`, { params }),
  getPayment: (id) => axios.get(`${API}/payments/${id}`),
  createPayment: (data) => axios.post(`${API}/payments`, data),
  updatePayment: (id, data) => axios.put(`${API}/payments/${id}`, data),
};

// Expense API
export const expenseAPI = {
  getExpenses: (params) => axios.get(`${API}/expenses`, { params }),
  getExpense: (id) => axios.get(`${API}/expenses/${id}`),
  createExpense: (data) => axios.post(`${API}/expenses`, data),
  updateExpense: (id, data) => axios.put(`${API}/expenses/${id}`, data),
};

// Government Receipt API
export const receiptAPI = {
  getReceipts: (params) => axios.get(`${API}/govt-receipts`, { params }),
  createReceipt: (data) => axios.post(`${API}/govt-receipts`, data),
};

// Ledger API
export const ledgerAPI = {
  getPartyLedger: (partyId, params) => axios.get(`${API}/ledgers/${partyId}`, { params }),
  exportExcel: (partyId, params) => axios.get(`${API}/ledgers/${partyId}/export/excel`, { params, responseType: 'blob' }),
  exportPdf: (partyId, params) => axios.get(`${API}/ledgers/${partyId}/export/pdf`, { params, responseType: 'blob' }),
};

// Reports API
export const reportsAPI = {
  getDuesSummary: (params) => axios.get(`${API}/reports/dues-summary`, { params }),
  getBillRegister: (params) => axios.get(`${API}/reports/bill-register`, { params }),
  getPaymentRegister: (params) => axios.get(`${API}/reports/payment-register`, { params }),
  getExpenseRegister: (params) => axios.get(`${API}/reports/expense-register`, { params }),
  getSiteProfit: (params) => axios.get(`${API}/reports/site-profit`, { params }),
  getPartyOutstanding: (params) => axios.get(`${API}/reports/party-outstanding`, { params }),
  getBankBook: (params) => axios.get(`${API}/reports/bank-book`, { params }),
  getCheckingSummary: () => axios.get(`${API}/reports/checking-summary`),
  getChallanRegister: (params) => axios.get(`${API}/reports/challan-register`, { params }),
  exportExcel: (params) => axios.get(`${API}/reports/export/excel`, { params, responseType: 'blob' }),
  exportPdf: (params) => axios.get(`${API}/reports/export/pdf`, { params, responseType: 'blob' }),
};

// Checking API
export const checkingAPI = {
  getPendingEntries: (module) => axios.get(`${API}/checking/pending`, { params: { module } }),
  openEntry: (module, entryId, body) => axios.post(`${API}/checking/${module}/${entryId}/open`, body || {}),
  verifyEntry: (module, entryId, data) => axios.post(`${API}/checking/${module}/${entryId}/verify`, data),
  getAuditLog: (params) => axios.get(`${API}/checking/audit`, { params }),
};

// Loan API
export const loanAPI = {
  // Legacy (old module)
  getLoans: (status) => axios.get(`${API}/loans`, { params: { status } }),
  createLoan: (data) => axios.post(`${API}/loans`, data),
  getInterestEntries: (loanId) => axios.get(`${API}/loans/${loanId}/interest-entries`),
  createInterestEntry: (loanId, data) => axios.post(`${API}/loans/${loanId}/interest-entries`, data),
  // New Loan Module v2
  getLenders: () => axios.get(`${API}/loans-v2/lenders`),
  getLoansV2: (params) => axios.get(`${API}/loans-v2`, { params }),
  createLoanV2: (data) => axios.post(`${API}/loans-v2`, data),
  getLoanV2: (id) => axios.get(`${API}/loans-v2/${id}`),
  updateLoanV2: (id, data) => axios.put(`${API}/loans-v2/${id}`, data),
  getSchedule: (id, params) => axios.get(`${API}/loans-v2/${id}/schedule`, { params }),
  overrideInterest: (loanId, schedId, data) => axios.patch(`${API}/loans-v2/${loanId}/schedule/${schedId}`, data),
  addDisbursement: (id, data) => axios.post(`${API}/loans-v2/${id}/disbursements`, data),
  getDisbursements: (id) => axios.get(`${API}/loans-v2/${id}/disbursements`),
  addPayment: (id, data) => axios.post(`${API}/loans-v2/${id}/payments`, data),
  getPayments: (id) => axios.get(`${API}/loans-v2/${id}/payments`),
  getAudit: (id) => axios.get(`${API}/loans-v2/${id}/audit`),
};

// Staff Advance API
export const advanceAPI = {
  getAdvances: (staffPartyId, status) => axios.get(`${API}/staff-advances`, { params: { staff_party_id: staffPartyId, status } }),
  createAdvance: (data) => axios.post(`${API}/staff-advances`, data),
  settleAdvance: (advanceId, data) => axios.post(`${API}/staff-advances/${advanceId}/settle`, data),
};

// Attachment API
export const attachmentAPI = {
  addAttachment: (module, entityId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return axios.post(`${API}/${module}/${entityId}/attachments`, formData, { headers: { 'Content-Type': 'multipart/form-data' } });
  },
  removeAttachment: (module, entityId, filename) => axios.delete(`${API}/${module}/${entityId}/attachments/${filename}`),
  getFileUrl: (path) => `${API}/files${path.replace('/uploads', '')}`,
};

// Inventory API
export const inventoryAPI = {
  getDashboard: (siteId) => axios.get(`${API}/inventory/dashboard`, { params: { site_id: siteId } }),
  getStock: (params) => axios.get(`${API}/inventory/stock`, { params }),
  getStockLedger: (itemId, params) => axios.get(`${API}/inventory/stock-ledger/${itemId}`, { params }),
  createGRN: (data) => axios.post(`${API}/inventory/grn`, data),
  createConsumption: (data) => axios.post(`${API}/inventory/consumption`, data),
  createTransfer: (data) => axios.post(`${API}/inventory/transfer`, data),
  getTransfers: (status) => axios.get(`${API}/inventory/transfers`, { params: { status } }),
  approveTransfer: (id) => axios.post(`${API}/inventory/transfer/${id}/approve`),
  createAdjustment: (data) => axios.post(`${API}/inventory/adjustment`, data),
  getTransactions: (params) => axios.get(`${API}/inventory/transactions`, { params }),
  getValuationReport: (siteId) => axios.get(`${API}/inventory/reports/valuation`, { params: { site_id: siteId } }),
  getMovementReport: (params) => axios.get(`${API}/inventory/reports/movement`, { params }),
  setReorderLevel: (stockId, minStock, reorderLevel) => axios.put(`${API}/inventory/stock/${stockId}/reorder`, null, { params: { min_stock: minStock, reorder_level: reorderLevel } }),
};

// Audit API
export const auditAPI = {
  getLogs: (params) => axios.get(`${API}/audit-logs`, { params }),
};

// Dashboard API
export const dashboardAPI = {
  getStats: () => axios.get(`${API}/dashboard/stats`),
  getRecentActivity: (limit) => axios.get(`${API}/dashboard/recent-activity`, { params: { limit } }),
  getAnalytics: () => axios.get(`${API}/dashboard/analytics`),
  getKpiPack: (params) => axios.get(`${API}/kpi/pack`, { params }),
};

// Upload API
export const uploadAPI = {
  upload: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return axios.post(`${API}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  }
};

// Masters API
const MASTERS_API = `${BACKEND_URL}/api/masters`;
export const mastersAPI = {
  // Units
  getUnits: (unitType) => axios.get(`${MASTERS_API}/units`, { params: { unit_type: unitType } }),
  createUnit: (data) => axios.post(`${MASTERS_API}/units`, data),
  // Item Categories
  getItemCategories: () => axios.get(`${MASTERS_API}/item-categories`),
  createItemCategory: (data) => axios.post(`${MASTERS_API}/item-categories`, data),
  // Expense Categories
  getExpenseCategories: () => axios.get(`${MASTERS_API}/expense-categories`),
  // Vehicles
  getVehicles: () => axios.get(`${MASTERS_API}/vehicles`),
  // Labour Categories
  getLabourCategories: () => axios.get(`${MASTERS_API}/labour-categories`),
  // Equipment
  getEquipment: () => axios.get(`${MASTERS_API}/equipment`),
  // HSN Codes
  getHSNCodes: (search) => axios.get(`${MASTERS_API}/hsn-codes`, { params: { search } }),
  // Smart Selectors
  smartItemSearch: (search, params) => axios.get(`${MASTERS_API}/smart/items`, { params: { search, ...params } }),
  smartSupplierSearch: (search, params) => axios.get(`${MASTERS_API}/smart/suppliers`, { params: { search, ...params } }),
  smartPartySearch: (search, params) => axios.get(`${MASTERS_API}/smart/parties`, { params: { search, ...params } }),
  smartVehicleSearch: (search, params) => axios.get(`${MASTERS_API}/smart/vehicles`, { params: { search, ...params } }),
  getUnitsForItem: (itemId) => axios.get(`${MASTERS_API}/smart/units-for-item/${itemId}`),
  getSuppliersForItem: (itemId, siteId) => axios.get(`${MASTERS_API}/smart/suppliers-for-item/${itemId}`, { params: { site_id: siteId } }),
  getSmartRate: (itemId, supplierId) => axios.get(`${MASTERS_API}/smart/rate`, { params: { item_id: itemId, supplier_id: supplierId } }),
};

// Site Transfer API
export const siteTransferAPI = {
  list: (params) => axios.get(`${API}/site-transfers`, { params }),
  get: (id) => axios.get(`${API}/site-transfers/${id}`),
  create: (data) => axios.post(`${API}/site-transfers`, data),
  approve: (id) => axios.post(`${API}/site-transfers/${id}/approve`),
  dispatch: (id) => axios.post(`${API}/site-transfers/${id}/dispatch`),
  receive: (id) => axios.post(`${API}/site-transfers/${id}/receive`),
  close: (id) => axios.post(`${API}/site-transfers/${id}/close`),
};

// Site Transfer Reports API
export const siteTransferReportsAPI = {
  catalog: () => axios.get(`${API}/site-transfer-reports/catalog`),
  summary: (params) => axios.get(`${API}/site-transfer-reports/summary`, { params }),
  inTransit: (params) => axios.get(`${API}/site-transfer-reports/in-transit`, { params }),
  bySource: (params) => axios.get(`${API}/site-transfer-reports/by-source`, { params }),
  byDestination: (params) => axios.get(`${API}/site-transfer-reports/by-destination`, { params }),
  byItem: (params) => axios.get(`${API}/site-transfer-reports/by-item`, { params }),
  register: (params) => axios.get(`${API}/site-transfer-reports/register`, { params }),
  valueImpact: (params) => axios.get(`${API}/site-transfer-reports/value-impact`, { params }),
  warehouseMovement: (params) => axios.get(`${API}/site-transfer-reports/warehouse-movement`, { params }),
  delayedReceipts: (params) => axios.get(`${API}/site-transfer-reports/delayed-receipts`, { params }),
  exceptions: (params) => axios.get(`${API}/site-transfer-reports/exceptions`, { params }),
};

// Outstanding API
export const outstandingAPI = {
  payables: (params) => axios.get(`${API}/outstanding/payables`, { params }),
  receivables: (params) => axios.get(`${API}/outstanding/receivables`, { params }),
  receivableEntries: (params) => axios.get(`${API}/outstanding/receivable-entries`, { params }),
  createReceivableEntry: (data) => axios.post(`${API}/outstanding/receivable-entries`, data),
  updateReceivableEntry: (id, data) => axios.put(`${API}/outstanding/receivable-entries/${id}`, data),
};

// Salary API
export const salaryAPI = {
  getEntries: (params) => axios.get(`${API}/salary/entries`, { params }),
  createEntry: (data) => axios.post(`${API}/salary/entries`, data),
  getSiteResolution: (staffPartyId) => axios.get(`${API}/salary/site-resolution/${staffPartyId}`),
};

// Saved Filters API
export const savedFiltersAPI = {
  list: (page) => axios.get(`${API}/saved-filters`, { params: { page } }),
  create: (data) => axios.post(`${API}/saved-filters`, data),
  remove: (id) => axios.delete(`${API}/saved-filters/${id}`),
};

// Token Refresh
export const refreshToken = () => axios.post(`${API}/auth/refresh`);

// Helper function to format currency
export const formatCurrency = (amount) => {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0
  }).format(amount || 0);
};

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
  authAPI, userAPI, designationAPI, projectAPI, siteAPI, partyAPI, itemAPI, bankAPI,
  challanAPI, billAPI, paymentAPI, expenseAPI, receiptAPI, checkingAPI,
  loanAPI, advanceAPI, auditAPI, dashboardAPI, uploadAPI, ledgerAPI, reportsAPI, attachmentAPI,
  mastersAPI, inventoryAPI
};
