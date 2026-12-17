// Owner 2026-12-17: Sign out = every session of this person stops (website and every phone), not only this browser.
// A plain request (no 401 auto sign-out loop) to the same API host as the rest of the website (R-BUG-556).
// True only when the server said yes (R-BUG-576: an expired token's 401 signs no one out); false when unreachable or slow (R-BUG-547 / 588).
import { toast } from 'sonner';
import { BACKEND_URL } from './backendUrl';

export const signOutAll = () => {
  const token = localStorage.getItem('token');
  if (!token) return Promise.resolve(true);
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), 8000);   // a hung server never keeps Logout waiting
  return fetch(`${BACKEND_URL}/api/auth/sign-out-all`, { method: 'POST', headers: { Authorization: `Bearer ${token}` }, keepalive: true, signal: stop.signal })
    .then(r => r.ok).catch(() => false).finally(() => clearTimeout(timer));
};

// Logout (website and CEO, R-BUG-578): this browser always signs out; the warning says when other devices may still be signed in.
export const signOutHere = (logout, navigate) => signOutAll().then(ok => { if (!ok) toast.error(NOT_EVERYWHERE, { duration: 12000 }); logout(); navigate('/login'); });

export const NOT_EVERYWHERE = 'Internet / server ki dikkat se doosre devices par sign out nahi hua. Dobara sign in karke Settings → Account → "Sab jagah se sign out" dabaiye.';
