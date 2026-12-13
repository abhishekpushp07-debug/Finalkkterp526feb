import React, { lazy, Suspense, useState } from 'react';
import { CheckCircle2, ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { canVisitPage } from '../../services/pagePolicies';

const VerifyPopup = lazy(() => import('../../pages/CheckingPage').then(m => ({ default: m.VerifyPopup })));
// One review session per open report page: the server keeps each entry's 30-second clock across reopen / refresh.
const SESSION = crypto.randomUUID ? crypto.randomUUID() : `rs-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`; const CLASSIC = ['bills', 'challans', 'payments', 'expenses', 'govt_receipts', 'salary_slips', 'staff_advances'];  // other types: the Checking 'new type' detail

// Approval Workflow row -> the same Checking window (30-second rule, tick, Pass / Reject / Flag), one entry at a time.
export const CheckFromReport = ({ row, testId, onDone }) => {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [done, setDone] = useState(false);
  if (!row.check_module || !canVisitPage(user, '/checking')) return null;
  if (done) return <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700" data-testid={`${testId}-done`}><CheckCircle2 size={14} />Ho gaya</span>;
  if (row.check_mine) return <span className="text-xs font-medium text-slate-400" title="Apni entry khud check nahi hoti" data-testid={`${testId}-mine`}>Aapki entry</span>;
  if (row.check_first_mine) return <span className="text-xs font-medium text-amber-700" title="2nd Opinion koi doosra checker dega" data-testid={`${testId}-first-mine`}>Pehla faisla aapka</span>;
  const entry = { _module: row.check_module, _label: row.check_label, id: row.check_id, _ref: row.ref, amount: row.amount, site_name: row.site, party_name: row.party, _amount: row.amount, _generic: !CLASSIC.includes(row.check_module),
    created_at: row.date, checked_status: row.stage === 'senior review' ? 'flagged' : 'unchecked' };
  // Clicks and keys inside the popup must not reach the row (the row opens the entry in a new tab).
  const keep = e => e.stopPropagation();
  return <span onClick={keep} onKeyDown={keep} className="inline-flex">
    <button type="button" onClick={() => setOpen(true)} data-testid={testId}
      className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-bold text-white shadow-sm transition-colors hover:bg-rose-700">
      <ShieldCheck size={14} />Check</button>
    {open && <Suspense fallback={null}>
      <VerifyPopup entry={entry} pageSessionId={SESSION} onClose={() => setOpen(false)} onVerified={() => { setOpen(false); setDone(true); onDone?.(); }} />
    </Suspense>}
  </span>;
};
