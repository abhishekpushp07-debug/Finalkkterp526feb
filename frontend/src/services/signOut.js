// Owner 2026-12-17: Sign out = every session of this person stops (website and every phone), not only this browser.
// A plain request (no 401 auto sign-out loop) to the same API host as the rest of the website (R-BUG-556).
// Resolves true when the server ended every session; false when it could not be reached (R-BUG-547: the screen says so).
import { BACKEND_URL } from './backendUrl';

export const signOutAll = () => {
  const token = localStorage.getItem('token');
  if (!token) return Promise.resolve(true);
  return fetch(`${BACKEND_URL}/api/auth/sign-out-all`, { method: 'POST', headers: { Authorization: `Bearer ${token}` }, keepalive: true })
    .then(r => r.ok || r.status === 401).catch(() => false);
};

export const NOT_EVERYWHERE = 'Internet / server ki dikkat se doosre devices par sign out nahi hua. Dobara sign in karke Settings → Account → "Sab jagah se sign out" dabaiye.';
