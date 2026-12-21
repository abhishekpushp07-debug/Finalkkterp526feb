// An entry's Checking word on a list or entry page; a checker gets a "Check" button that opens the same Checking window right here,
// so after Pass / Reject / 2nd Opinion he is still on this list (30-second rule, maker-checker and site access stay on the server).
import React, { lazy, Suspense, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { canVisitPage } from '../../services/pagePolicies';
import { CheckStatusText } from './CheckStatusBadge';

const VerifyPopup = lazy(() => import('../../pages/CheckingPage').then(m => ({ default: m.VerifyPopup })));
const SESSION = crypto.randomUUID ? crypto.randomUUID() : `ch-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
const WAITING = new Set(['unchecked', 'flagged']);
const keep = e => e.stopPropagation();   // clicks in the popup never reach the row (the row opens the entry)

const canCheck = (user, hasPermission, entry) => WAITING.has(entry.checked_status || 'unchecked') && entry.status !== 'reversed'
  && ![entry.created_by, entry.updated_by].includes(user?.id) && hasPermission('checking_verify') && canVisitPage(user, '/checking');

export const CheckHere = ({ module, entry, testId, onDone, children }) => {
  const { user, hasPermission } = useAuth();
  const [open, setOpen] = useState(false);
  return <span onClick={keep} onKeyDown={keep} className="inline-flex flex-wrap items-center gap-1.5">
    {children || <CheckStatusText status={entry.checked_status} testId={testId} />}
    {canCheck(user, hasPermission, entry) && <button type="button" onClick={() => setOpen(true)} data-testid={`${testId}-open`} title="Yahin check kariye"
      className="inline-flex items-center gap-1 rounded-md bg-rose-600 px-2 py-0.5 text-[11px] font-bold text-white shadow-sm transition-colors hover:bg-rose-700">
      <ShieldCheck size={12} aria-hidden="true" />Check</button>}
    {open && <Suspense fallback={null}><VerifyPopup entry={{ ...entry, _module: module }} pageSessionId={SESSION} onClose={() => setOpen(false)}
      onVerified={() => { setOpen(false); onDone?.(); }} /></Suspense>}
  </span>;
};
