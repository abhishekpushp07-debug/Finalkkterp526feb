// One-tap "open this entry's Checking window" between list rows: a small shared wish that the right row picks up.
import { useEffect, useSyncExternalStore } from 'react';
import { toast } from 'sonner';

let wanted = null;
const listeners = new Set();
const subscribe = fn => { listeners.add(fn); return () => listeners.delete(fn); };

// wish = { module, id } for one entry, or { module, first: true, not: [ids] } for the first waiting entry of the next page.
export const ask = (wish, missed, wait) => {
  wanted = wish;
  listeners.forEach(fn => fn());
  setTimeout(() => { if (wanted === wish) { wanted = null; toast.info(missed); } }, wait);
};

// Only one copy opens, even if the row is drawn twice (table column + phone card).
export const useOpenWhenAsked = (module, id, open, waiting) => {
  const want = useSyncExternalStore(subscribe, () => wanted);
  useEffect(() => {
    const wish = wanted;
    if (!want || wish?.module !== module) return;
    if (wish.id === id || (wish.first && waiting && !wish.not.includes(id))) { wanted = null; open(true); }
  }, [want, module, id, open, waiting]);
};
