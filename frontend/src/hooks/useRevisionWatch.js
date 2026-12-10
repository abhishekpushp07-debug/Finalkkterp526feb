import { useEffect, useRef } from 'react';
import api from '../services/managedAxios';

// Pocket 5: while the page is open and visible, ask the company's save counter every few seconds; when it moves (a save by anyone), call onChange.
// `seen`: a ref with the revision the page's own figures were read at (R-BUG-280: a save between that read and the first ask is not missed).
export const useRevisionWatch = (onChange, everyMs = 5000, seen = null) => {
  const last = useRef(null);
  const fired = useRef(null);   // the revision already reloaded for (one reload per seen save)
  const latest = useRef(onChange);
  latest.current = onChange;
  useEffect(() => {
    let stop = false;
    const tick = async () => {
      if (stop || document.visibilityState !== 'visible') return;
      try {
        const { data } = await api.get('/api/home/revision', { noCache: true });
        if (stop) return;
        const moved = last.current !== null && data.revision !== last.current;
        const stale = seen?.current != null && seen.current < data.revision;   // the figures on screen were read before this save
        if ((moved || stale) && fired.current !== data.revision) { fired.current = data.revision; latest.current?.(); }
        last.current = data.revision;
      } catch { /* a busy or failed tick is simply asked again next time */ }
    };
    tick();
    const timer = setInterval(tick, everyMs);
    return () => { stop = true; clearInterval(timer); };
  }, [everyMs, seen]);
};
