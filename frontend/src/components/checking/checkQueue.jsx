// Who may check an entry on a list, and after a check the one-tap "next entry" of that same list.
import { useEffect, useSyncExternalStore } from 'react';
import { toast } from 'sonner';
import { canVisitPage } from '../../services/pagePolicies';

const WAITING = new Set(['unchecked', 'flagged']);
export const canCheck = (user, hasPermission, entry) => WAITING.has(entry.checked_status || 'unchecked') && entry.status !== 'reversed'
  && ![entry.created_by, entry.updated_by].includes(user?.id) && hasPermission('checking_verify') && canVisitPage(user, '/checking');

let wanted = null;
const listeners = new Set();
const subscribe = fn => { listeners.add(fn); return () => listeners.delete(fn); };
const nameOf = r => [r.payment_no || r.bill_no || r.company_challan_no || r.challan_no || r.expense_no, r.party_name || r.paid_to].filter(Boolean).join(' · ');

const ask = next => {
  wanted = next;
  listeners.forEach(fn => fn());
  setTimeout(() => { if (wanted === next) { wanted = null; toast.info('Ye entry ab is list mein nahi dikh rahi'); } }, 2000);
};

// Called after a Pass / Reject / 2nd Opinion from a list: offers the next entry still waiting for this checker (after this one, then from the top).
export const offerNext = (module, entry, rows, eligible) => {
  if (!rows) return;
  const at = rows.findIndex(r => r.id === entry.id);
  const next = [...rows.slice(at + 1), ...rows.slice(0, Math.max(at, 0))].find(r => r.id !== entry.id && eligible(r));
  if (!next) { toast.success('Is list mein aapke check ke liye aur koi entry nahi bachi', { id: 'check-next' }); return; }
  toast('Agli entry check kariye', { id: 'check-next', description: nameOf(next), duration: 15000,
    action: { label: <span data-testid="check-next-btn">Agli check karo</span>, onClick: () => ask({ module, id: next.id }) } });
};

// The list row whose entry was asked for opens its Checking window (only one copy opens, even if the row is drawn twice).
export const useOpenWhenAsked = (module, id, open) => {
  const want = useSyncExternalStore(subscribe, () => wanted);
  useEffect(() => { if (want && wanted?.module === module && wanted.id === id) { wanted = null; open(true); } }, [want, module, id, open]);
};
