import { useEffect, useRef } from 'react';
import api from '../services/managedAxios';

// Pocket 5: while the page is open and visible, ask the company's save counter every few seconds; when it moves (a save by anyone), call onChange.
export const useRevisionWatch = (onChange, everyMs = 5000) => {
  const last = useRef(null);
  const latest = useRef(onChange);
  latest.current = onChange;
  useEffect(() => {
    let stop = false;
    const tick = async () => {
      if (stop || document.visibilityState !== 'visible') return;
      try {
        const { data } = await api.get('/api/home/revision', { noCache: true });
        if (stop) return;
        if (last.current !== null && data.revision !== last.current) latest.current?.();
        last.current = data.revision;
      } catch { /* a busy or failed tick is simply asked again next time */ }
    };
    tick();
    const timer = setInterval(tick, everyMs);
    return () => { stop = true; clearInterval(timer); };
  }, [everyMs]);
};
