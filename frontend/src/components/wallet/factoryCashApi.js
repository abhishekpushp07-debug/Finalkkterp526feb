import axios from '../../services/managedAxios';

export const walletApi = axios.create({ baseURL: process.env.REACT_APP_BACKEND_URL });
walletApi.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

export const errorText = (err, fallback) => {
  const detail = err?.response?.data?.detail;
  return typeof detail === 'string' ? detail : fallback;
};
