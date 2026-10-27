import React from 'react';
import { TriangleAlert, LockKeyhole } from 'lucide-react';

export const LinkReconciliation = ({ reconciliation }) => {
  if (!reconciliation) return null;
  const warnings = reconciliation.checks.filter(check => check.status === 'warning');
  const restricted = reconciliation.checks.filter(check => check.status === 'restricted');
  const unresolved = reconciliation.checks.filter(check => check.status === 'unresolved');
  return <section className="space-y-3 border-b pb-4" data-testid="linked-posting-reconciliation">
    <h2 className="text-base font-semibold" data-testid="linked-posting-status">
      {warnings.length ? 'Linked posting needs review' : reconciliation.status === 'not_evaluated'
        ? 'Expected postings not evaluated' : unresolved.length ? 'Source unresolved' : restricted.length ? 'Posting checks partly restricted' : 'Recorded posting checks matched'}
    </h2>
    {warnings.map(check => <div key={check.key} role="alert" className="flex items-start gap-2 border-l-2 border-amber-500 bg-amber-50 p-3 text-sm text-amber-950" data-testid={`posting-warning-${check.key}`}>
      <TriangleAlert size={18} className="shrink-0 mt-0.5" aria-hidden="true" />
      <div className="min-w-0 break-words"><p className="font-semibold">{check.title}</p><p>{check.message}</p>
        {check.expected_amount != null && <p className="mt-1" data-testid={`posting-amounts-${check.key}`}>Recorded: {check.expected_amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })} · Linked: {check.linked_amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}</p>}
        {check.unmatched_records != null && <p data-testid={`posting-unmatched-${check.key}`}>Unmatched records: {check.unmatched_records}</p>}
        {check.issue_kind && <p className="capitalize" data-testid={`posting-kind-${check.key}`}>{check.issue_kind} posting</p>}
        {check.issue_counts && <p data-testid={`posting-issues-${check.key}`}>Missing: {check.issue_counts.missing} · Duplicate: {check.issue_counts.duplicate} · Inconsistent: {check.issue_counts.inconsistent}</p>}
      </div>
    </div>)}
    {restricted.map(check => <p key={check.key} className="flex gap-2 text-xs text-slate-600" data-testid={`posting-restricted-${check.key}`}><LockKeyhole size={14} className="shrink-0" />{check.title}: {check.message}</p>)}
    {unresolved.map(check => <p key={check.key} role="status" className="border-l-2 border-amber-500 bg-amber-50 p-3 text-sm text-amber-950" data-testid={`posting-unresolved-${check.key}`}>{check.message}</p>)}
    <p className="text-xs text-slate-500" data-testid="linked-posting-check-basis">{reconciliation.basis}</p>
  </section>;
};