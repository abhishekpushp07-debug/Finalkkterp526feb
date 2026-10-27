import { useRef } from 'react';
import api from '../services/managedAxios';

export const financialError = (error, fallback = 'Save could not be completed') => {
  const detail = error.response?.data?.detail;
  return typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(d => d.msg).join('; ') : detail?.message || error.message || fallback;
};

export const useFinancialSave = () => {
  const attempt = useRef(null);
  return async (url, payload) => {
    const signature = JSON.stringify({ url, payload });
    if (attempt.current?.promise) return attempt.current.promise;
    if (attempt.current?.uncertain && attempt.current.signature !== signature) throw new Error('The last save outcome is unconfirmed. Retry its original details before starting another save.');
    if (attempt.current?.signature !== signature) attempt.current = { signature, key: crypto.randomUUID() };
    const current = attempt.current;
    current.promise = api.post(url, payload, { headers: { 'Idempotency-Key': current.key } });
    try {
      const response = await current.promise;
      attempt.current = null;
      return response;
    } catch (error) {
      const status = error.response?.status;
      const rolledBack = error.response?.headers?.['x-business-command-state'] === 'rolled_back';
      if (rolledBack || (status >= 400 && status < 500 && status !== 423)) attempt.current = null;
      else current.uncertain = true;
      throw error;
    } finally { current.promise = null; }
  };
};