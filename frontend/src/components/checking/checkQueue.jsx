// Who may check an entry on a list, and after a check the one-tap next waiting entry (after this row, then from the top, then the next page).
import { toast } from 'sonner';
import { canVisitPage } from '../../services/pagePolicies';
import { isFirstChecker, isMyEntry } from '../../services/makerChecker';
import { ask } from './checkAsk';
export { useOpenWhenAsked } from './checkAsk';

const WAITING = new Set(['unchecked', 'flagged']);
export const canCheck = (user, hasPermission, entry) => WAITING.has(entry.checked_status || 'unchecked') && entry.status !== 'reversed'
  && !isMyEntry(entry, user) && !isFirstChecker(entry, user) && hasPermission('checking_verify') && canVisitPage(user, '/checking');

const nameOf = r => [r.payment_no || r.bill_no || r.company_challan_no || r.challan_no || r.expense_no, r.party_name || r.paid_to].filter(Boolean).join(' · ');

// more: opens the list's next page (absent on the last page); its first entry waiting for this checker then opens by itself.
const offerPage = (module, rows, more) => {
  if (!more) { toast.success('Is page par aapke check ke liye aur koi entry nahi bachi', { id: 'check-next' }); return; }
  toast('Is page par sab check ho gayi', { id: 'check-next', description: 'Agle page par aur entries ho sakti hain', duration: 15000,
    action: { label: <span data-testid="check-next-page-btn">Agla page kholo</span>,
      onClick: () => { more(); ask({ module, first: true, not: rows.map(r => r.id) }, 'Agle page par aapke check ke liye koi entry nahi mili', 10000); } } });
};

export const offerNext = (module, entry, { rows, more }, eligible) => {
  if (!rows) return;
  const at = rows.findIndex(r => r.id === entry.id);
  const next = [...rows.slice(at + 1), ...rows.slice(0, Math.max(at, 0))].find(r => r.id !== entry.id && eligible(r));
  if (!next) { offerPage(module, rows, more); return; }
  toast('Agli entry check kariye', { id: 'check-next', description: nameOf(next), duration: 15000,
    action: { label: <span data-testid="check-next-btn">Agli check karo</span>, onClick: () => ask({ module, id: next.id }, 'Ye entry ab is list mein nahi dikh rahi', 8000) } });
};
