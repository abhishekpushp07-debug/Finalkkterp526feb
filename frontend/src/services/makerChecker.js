// Maker-checker (owner rule): whoever made or last changed an entry never checks it; someone else does.
export const MAKER_NOTE = 'Aapki entry — koi doosra check karega';

export const isMyEntry = (entry, user) => Boolean(user?.id && entry && [entry.created_by, entry.updated_by].includes(user.id));

// 2nd Opinion (owner rule 2026-12): the checker who first rejected or flagged an entry never gives its 2nd Opinion.
export const FIRST_NOTE = 'Pehla faisla aapka — 2nd Opinion koi doosra checker dega';

export const isFirstChecker = (entry, user) => Boolean(user?.id && entry?.checked_status === 'flagged' && entry.flagged_by && entry.flagged_by === user.id);

// "Reject · Step Checker · 04 Dec: reason" — who sent the entry to 2nd Opinion, and why.
export const firstOpinionText = entry => {
  const kind = entry?.flag_kind === 'reject' ? 'Reject' : 'Flag';
  return [kind, entry?.flagged_by_name].filter(Boolean).join(' · ');
};
