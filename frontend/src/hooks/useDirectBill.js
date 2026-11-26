import { useEffect, useState } from 'react';
import axios from '../services/managedAxios';

let cached = null;
const listeners = new Set();
const publish = value => { cached = value; listeners.forEach(fn => fn(value)); };

export const loadDirectBill = () => axios.get('/api/labour-register/direct-bill').then(r => { publish(r.data); return r.data; });
export const setDirectBill = on => axios.put('/api/labour-register/direct-bill', { on }).then(r => { publish(r.data); return r.data; });

// Owner switch for the direct "New Bill"; null while loading (callers hide New Bill until it is known).
export const useDirectBill = (enabled = true) => {
  const [value, setValue] = useState(cached);
  useEffect(() => {
    listeners.add(setValue);
    if (enabled && !cached) loadDirectBill().catch(() => publish({ direct_bill: false, can_change: false }));
    return () => listeners.delete(setValue);
  }, [enabled]);
  return value;
};
