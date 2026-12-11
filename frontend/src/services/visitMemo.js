// Drill-down figures kept for this visit only (memory, never saved): the same view reopens at once,
// then refreshes quietly from the server. A new sign-in or company has a different token, so it never sees these.
const memo = new Map();
const LIMIT = 30;

export const visitKey = (...parts) => {
  let who = '';
  try { who = (localStorage.getItem('token') || '').slice(-16); } catch { /* private mode */ }
  return JSON.stringify([who, ...parts]);
};

export const remembered = key => memo.get(key);

export const remember = (key, value) => {
  memo.delete(key);
  memo.set(key, value);
  if (memo.size > LIMIT) memo.delete(memo.keys().next().value);
};
