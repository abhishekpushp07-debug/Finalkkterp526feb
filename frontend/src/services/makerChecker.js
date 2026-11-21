// Maker-checker (owner rule): whoever made or last changed an entry never checks it; someone else does.
export const MAKER_NOTE = 'Aapki entry — koi doosra check karega';

export const isMyEntry = (entry, user) => Boolean(user?.id && entry && [entry.created_by, entry.updated_by].includes(user.id));
