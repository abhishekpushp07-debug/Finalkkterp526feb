import axios from './managedAxios';
import { BACKEND_URL } from './backendUrl';
const base = `${BACKEND_URL}/api/opening-balances`;
export const openingAPI = {
  catalog: () => axios.get(`${base}/catalog`),
  existing: () => axios.get(`${base}/existing`),
  export: (params) => axios.get(`${base}/export`, { params }),
  sources: (params) => axios.get(`${base}/sources`, { params }),
  list: (params) => axios.get(base, { params }),
  detail: (id) => axios.get(`${base}/${id}`),
  edit: (id, body) => axios.put(`${base}/${id}`, body),
  create: (body, key) => axios.post(base, body, { headers: { 'Idempotency-Key': key } }),
  action: (id, action) => action === 'cancel' ? axios.delete(`${base}/${id}`) : axios.post(`${base}/${id}/${action}`, action === 'post' ? { confirmed: true } : {}),
};
export const openingError = e => {
  const detail = e.response?.data?.detail;
  return Array.isArray(detail) ? detail.map(x => x.msg).join('; ') : detail || 'Could not complete the request. Retry the same entry.';
};