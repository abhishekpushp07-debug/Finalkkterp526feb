// Salary TDS deposit: talks to /api/salary-tds. Every amount comes from the server; the screen only ticks lines.
import api from './managedAxios';

const BASE = '/api/salary-tds';
export const explain = (error, fallback) => (typeof error.response?.data?.detail === 'string' ? error.response.data.detail : fallback);

export const salaryTdsApi = {
  rejected: () => api.get(`${BASE}/rejected`).then(r => r.data.rows || []),
  pending: month => api.get(`${BASE}/pending`, { params: month ? { month } : {} }).then(r => r.data),
  deposit: body => api.post(`${BASE}/deposits`, body).then(r => r.data),
  edit: (id, body) => api.put(`${BASE}/deposits/${id}`, body).then(r => r.data),
  cancel: (id, body) => api.post(`${BASE}/deposits/${id}/cancel`, body).then(r => r.data),
  banks: () => api.get('/api/bank-accounts').then(r => r.data.accounts || []),
};
