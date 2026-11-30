import React, { createContext, useContext, useState, useEffect, useCallback, useRef, startTransition } from 'react';
import axios from 'axios';
import { installBusyReadRetry } from '../services/busyReadRetry';
import { BACKEND_URL } from '../services/backendUrl';
import { BLANK_EVENT } from '../services/blankScreen';
const API = `${BACKEND_URL}/api`;
// Auth requests must not be cancelled/deduplicated with page/report navigation.
const authClient = installBusyReadRetry(axios.create());

const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [company, setCompany] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sessionError, setSessionError] = useState(null);
  const [authAttempt, setAuthAttempt] = useState(0);
  const [token, setToken] = useState(localStorage.getItem('token'));
  // Emergency Lock: the server answered blank. The sign-in is dropped and the screen stays white until the page is opened again.
  const [blank, setBlank] = useState(false);
  useEffect(() => {
    const onBlank = () => { localStorage.removeItem('token'); setBlank(true); };
    window.addEventListener(BLANK_EVENT, onBlank);
    return () => window.removeEventListener(BLANK_EVENT, onBlank);
  }, []);
  const accessRefresh = useRef(null);
  const lastRefresh = useRef(0);
  // Token whose user/company came straight from the login response: re-verify in background, don't block the UI.
  const freshLogin = useRef(null);
  const refreshAccess = useCallback(async ({ maxAgeMs = 0 } = {}) => {
    if (!token) return;
    if (accessRefresh.current) return accessRefresh.current;
    if (maxAgeMs && Date.now() - lastRefresh.current < maxAgeMs) return;
    lastRefresh.current = Date.now();
    const activeToken = token;
    accessRefresh.current = authClient.get(`${API}/auth/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then(r => { if (localStorage.getItem('token') === activeToken) { setUser(r.data.user); setCompany(r.data.company); } })
      .finally(() => { accessRefresh.current = null; });
    return accessRefresh.current;
  }, [token]);
  useEffect(() => {
    const refresh = () => refreshAccess().catch(() => {});
    // Coming back to the tab re-checks access at most every 30s; a 403 always re-checks at once.
    const onFocus = () => refreshAccess({ maxAgeMs: 30000 }).catch(() => {});
    window.addEventListener('focus', onFocus);
    window.addEventListener('access-permissions-changed', refresh);
    return () => { window.removeEventListener('focus', onFocus); window.removeEventListener('access-permissions-changed', refresh); };
  }, [refreshAccess]);

  // Configure axios defaults
  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
    } else {
      delete axios.defaults.headers.common['Authorization'];
    }
  }, [token]);

  // Check auth on mount
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    const checkAuth = async () => {
      setSessionError(null);
      if (token) {
        const background = freshLogin.current === token;
        freshLogin.current = null;
        if (!background) setLoading(true);
        lastRefresh.current = Date.now();
        try {
          // index.html already asked /auth/me for this token while the code was downloading; no answer -> ask as before.
          const early = window.__earlyAuth;
          window.__earlyAuth = null;
          let me = early?.token === token ? await early.answer : null;
          if (!me?.user?.id) {
            me = (await authClient.get(`${API}/auth/me`, { signal: controller.signal, headers: { Authorization: `Bearer ${token}` } })).data;
          }
          if (active && localStorage.getItem('token') === token) {
            // One step with "loading off": the spinner stays until the screen's code is ready, so no second loader flashes.
            startTransition(() => { setUser(me.user); setCompany(me.company); if (!background) setLoading(false); });
            return;
          }
        } catch (error) {
          // An aborted request/network outage is not proof of invalid credentials.
          if (active && localStorage.getItem('token') === token) {
            if ([401, 403].includes(error.response?.status)) logout();
            else if (!background && !axios.isCancel(error)) setSessionError('Your sign-in is saved, but the server could not verify it. Retry the connection to continue.');
          }
        }
      }
      if (active) setLoading(false);
    };
    checkAuth();
    return () => { active = false; controller.abort(); };
  }, [token, authAttempt]);

  const retrySession = () => { setLoading(true); setSessionError(null); setAuthAttempt(value => value + 1); };

  const activateSession = (data) => {
    if (!data?.token || !data?.user?.id) throw new Error('Invalid authentication response');
    localStorage.setItem('token', data.token);
    freshLogin.current = data.token;
    setSessionError(null);
    setToken(data.token);
    setUser(data.user);
    setCompany(data.company || { code: data.company_code });
  };

  const signupCompany = async (companyName, phone, ownerName, ownerDigits4, pin, confirmPin) => {
    const response = await authClient.post(`${API}/auth/signup/company`, {
      company_name: companyName.trim(),
      phone: phone.trim(),
      owner_name: ownerName.trim(),
      owner_digits_4: ownerDigits4,
      pin,
      confirm_pin: confirmPin,
    });
    // Keep the confirmation/code visible. Activate only on the explicit Continue.
    return response.data;
  };

  const signupEmployee = async (companyCode, phone, name, pin, confirmPin) => {
    const response = await authClient.post(`${API}/auth/signup/employee`, {
      company_code: companyCode.replace(/\s/g, '').toUpperCase(),
      phone: phone.trim(),
      name: name.trim(),
      pin,
      confirm_pin: confirmPin,
    });
    return response.data;
  };

  // A login that gets no answer must not spin for ever: after 20 s the page says so and the person can try again.
  const login = async (companyCode, phone, pin) => {
    const response = await authClient.post(`${API}/auth/login`, {
      company_code: companyCode.replace(/\s/g, '').toUpperCase(),
      phone: phone.trim(),
      ...(pin ? { pin } : {}),
    }, { timeout: 20000 });
    // No session yet: the server asks for the PIN ("enter") or for a first PIN ("create").
    if (response.data?.pin_step) return response.data;
    activateSession(response.data);
    return response.data;
  };

  // First PIN of an old account (or after a reset); the person is signed in with it.
  const createPin = async (companyCode, phone, pin, confirmPin) => {
    const response = await authClient.post(`${API}/auth/pin/create`, {
      company_code: companyCode.replace(/\s/g, '').toUpperCase(),
      phone: phone.trim(),
      pin,
      confirm_pin: confirmPin,
    }, { timeout: 20000 });
    activateSession(response.data);
    return response.data;
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
    setCompany(null);
    setSessionError(null);
    setLoading(false);
  };

  // Auto-refresh token every 20 hours (tokens expire in 24h)
  useEffect(() => {
    if (!token) return;
    const REFRESH_INTERVAL = 20 * 60 * 60 * 1000; // 20 hours
    const timer = setInterval(async () => {
      try {
        const res = await authClient.post(`${API}/auth/refresh`, {}, { headers: { Authorization: `Bearer ${token}` } });
        const newToken = res.data.token;
        if (localStorage.getItem('token') !== token) return;
        localStorage.setItem('token', newToken);
        setToken(newToken);
      } catch (error) {
        if (localStorage.getItem('token') === token && [401, 403].includes(error.response?.status)) logout();
      }
    }, REFRESH_INTERVAL);
    return () => clearInterval(timer);
  }, [token]);

  // Once a minute, only while this tab is in front: a very light "is this sign-in still good?" (a closed company answers blank).
  useEffect(() => {
    if (!token || blank) return undefined;
    const timer = setInterval(() => {
      if (document.hidden) return;
      authClient.get(`${API}/auth/alive`, { headers: { Authorization: `Bearer ${token}` } }).catch(error => {
        if (error.response?.status === 401 && localStorage.getItem('token') === token) logout();
      });
    }, 60000);
    return () => clearInterval(timer);
  }, [token, blank]);

  const hasPermission = (permission) => {
    if (!user) return false;
    if (user.is_owner || user.is_super_admin || (user.legacy_access && user.is_admin)) return true;
    if (permission.startsWith('master_')) {
      const feature = permission.slice(7);
      if (user.permission_keys?.some(key => key.startsWith(`masters.${feature}.`))) return true;
      if (feature === 'item' && user.permission_keys?.some(key => /^masters\.(unit|vehicle|equipment|item_category|expense_category|labour_category|hsn_code)\./.test(key))) return true;
    }
    if (permission === 'report_view' && user.permission_keys?.some(key => key.startsWith('reports.') && key.endsWith('.view'))) return true;
    return user.permission_keys?.includes(permission) || user.permissions?.includes(permission);
  };

  const canAccessSite = (siteId) => {
    if (!user) return false;
    if (user.is_owner || user.is_admin) return true;
    if (!user.assigned_site_ids || user.assigned_site_ids.length === 0) return true;
    return user.assigned_site_ids.includes(siteId);
  };

  const value = {
    user,
    company,
    loading,
    sessionError,
    retrySession,
    token,
    signupCompany,
    activateSession,
    signupEmployee,
    login,
    createPin,
    logout,
    hasPermission,
    refreshAccess,
    canAccessSite,
    blank,
    isAuthenticated: !!user && !!token
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export default AuthContext;
