// Client Portal (owner plan 2026-12-03): the client company list and the client tag on a site / Individual.
import { useCallback, useEffect, useState } from 'react';
import api from '../../services/managedAxios';

export const NONE = 'none';
export const words = (e, fallback) => (typeof e?.response?.data?.detail === 'string' ? e.response.data.detail : fallback);

export const useClients = (enabled = true) => {
  const [clients, setClients] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const reload = useCallback(async () => {
    if (!enabled) return;
    try { setClients((await api.get('/api/client-portal/clients')).data.clients || []); } catch { setClients([]); } finally { setLoaded(true); }
  }, [enabled]);
  useEffect(() => { reload(); }, [reload]);
  return { clients, loaded, reload };
};

export const clientName = (clients, id) => (id ? clients.find(c => c.id === id)?.name || '' : '');

// Saves only a real change; History keeps it. Returns the server's words, or '' when nothing changed.
export const saveClientTag = async (kind, recordId, before, after) => {
  const was = before && before !== NONE ? before : null;
  const now = after && after !== NONE ? after : null;
  if (!recordId || was === now) return '';
  const res = await api.put(`/api/client-portal/tag/${kind}/${recordId}`, { client_id: now });
  return res.data?.message || '';
};
