import React from 'react';

// One look for an entry's Checking state on its own page (Phase 2: a final Rejected entry counts nowhere).
const LOOK = {
  checked: ['checked-badge', 'Checked'],
  unchecked: ['unchecked-badge', 'Unchecked'],
  flagged: ['px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-800 border border-amber-300', '2nd Opinion'],
  rejected: ['px-2.5 py-0.5 rounded-full text-xs font-semibold bg-red-100 text-red-700 border border-red-300', 'Rejected'],
};

export const CheckStatusBadge = ({ status, testId }) => {
  const [cls, word] = LOOK[status] || LOOK.unchecked;
  return <span className={cls} data-testid={testId}>{word}</span>;
};

export const RejectedNote = ({ status, testId, fix = 'Edit karke' }) => status === 'rejected' ? (
  <div className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" data-testid={testId}>
    Rejected: is entry ki rakam kisi total, report ya baaki mein nahi judti. Sudhaar ke liye {fix} dobara Checking mein bhejiye.
  </div>
) : null;

// Small coloured word for a list cell.
const WORD = { checked: ['text-emerald-600', 'Checked'], unchecked: ['text-amber-600', 'Unchecked'], flagged: ['text-amber-700 font-semibold', '2nd Opinion'],
  rejected: ['text-red-600 font-semibold', 'Rejected'] };

export const CheckStatusText = ({ status, testId }) => {
  const [cls, word] = WORD[status] || WORD.unchecked;
  return <span className={`${cls} text-xs`} data-testid={testId}>{word}</span>;
};
