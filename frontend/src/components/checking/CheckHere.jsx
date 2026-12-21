// An entry's Checking word on a list or entry page; a checker's "Check" opens the Checking window right here (rules stay on the server).
import React, { lazy, Suspense, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { CheckStatusText } from './CheckStatusBadge';
import { canCheck, offerNext, useOpenWhenAsked } from './checkQueue';

const VerifyPopup = lazy(() => import('../../pages/CheckingPage').then(m => ({ default: m.VerifyPopup })));
const SESSION = crypto.randomUUID ? crypto.randomUUID() : `ch-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
const keep = e => e.stopPropagation();   // clicks in the popup never reach the row (the row opens the entry)

// rows: the list this entry is on, so after a check one tap opens the next entry waiting for this checker.
export const CheckHere = ({ module, entry, testId, onDone, rows, children }) => {
  const { user, hasPermission } = useAuth();
  const [open, setOpen] = useState(false);
  useOpenWhenAsked(module, entry.id, setOpen);
  return <span onClick={keep} onKeyDown={keep} className="inline-flex flex-wrap items-center gap-1.5">
    {children || <CheckStatusText status={entry.checked_status} testId={testId} />}
    {canCheck(user, hasPermission, entry) && <button type="button" onClick={() => setOpen(true)} data-testid={`${testId}-open`} title="Yahin check kariye"
      className="inline-flex items-center gap-1 rounded-md bg-rose-600 px-2 py-0.5 text-[11px] font-bold text-white shadow-sm transition-colors hover:bg-rose-700">
      <ShieldCheck size={12} aria-hidden="true" />Check</button>}
    {open && <Suspense fallback={null}><VerifyPopup entry={{ ...entry, _module: module }} pageSessionId={SESSION} onClose={() => setOpen(false)}
      onVerified={() => { setOpen(false); onDone?.(); offerNext(module, entry, rows, r => canCheck(user, hasPermission, r)); }} /></Suspense>}
  </span>;
};
