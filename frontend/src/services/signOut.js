// Owner 2026-12-17: Sign out = every session of this person stops (website and every phone), not only this browser.
// A plain request (no 401 auto sign-out loop); the screen signs out whatever the answer.
export const signOutAll = () => {
  const token = localStorage.getItem('token');
  if (!token) return Promise.resolve();
  return fetch(`${process.env.REACT_APP_BACKEND_URL}/api/auth/sign-out-all`, {
    method: 'POST', headers: { Authorization: `Bearer ${token}` }, keepalive: true,
  }).catch(() => {});
};
