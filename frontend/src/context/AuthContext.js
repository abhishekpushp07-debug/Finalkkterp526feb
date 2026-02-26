import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from '../services/managedAxios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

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
  const [token, setToken] = useState(localStorage.getItem('token'));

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
    const checkAuth = async () => {
      if (token) {
        try {
          const response = await axios.get(`${API}/auth/me`);
          setUser(response.data.user);
          setCompany(response.data.company);
        } catch (error) {
          console.error('Auth check failed:', error);
          logout();
        }
      }
      setLoading(false);
    };
    checkAuth();
  }, [token]);

  const signupCompany = async (companyName, phone, ownerName, companyCode) => {
    const response = await axios.post(`${API}/auth/signup/company`, {
      company_name: companyName,
      phone,
      owner_name: ownerName,
      company_code: companyCode,
    });
    const { token: newToken, user: userData } = response.data;
    localStorage.setItem('token', newToken);
    setToken(newToken);
    setUser(userData);
    setCompany({ code: response.data.company_code });
    return response.data;
  };

  const signupEmployee = async (companyCode, phone, name) => {
    const response = await axios.post(`${API}/auth/signup/employee`, {
      company_code: companyCode,
      phone,
      name
    });
    return response.data;
  };

  const login = async (companyCode, phone) => {
    const response = await axios.post(`${API}/auth/login`, {
      company_code: companyCode,
      phone
    });
    const { token: newToken, user: userData, company: companyData } = response.data;
    localStorage.setItem('token', newToken);
    setToken(newToken);
    setUser(userData);
    setCompany(companyData);
    return response.data;
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
    setCompany(null);
  };

  // Auto-refresh token every 20 hours (tokens expire in 24h)
  useEffect(() => {
    if (!token) return;
    const REFRESH_INTERVAL = 20 * 60 * 60 * 1000; // 20 hours
    const timer = setInterval(async () => {
      try {
        const res = await axios.post(`${API}/auth/refresh`);
        const newToken = res.data.token;
        localStorage.setItem('token', newToken);
        setToken(newToken);
      } catch {
        // Refresh failed - token likely expired, logout
        logout();
      }
    }, REFRESH_INTERVAL);
    return () => clearInterval(timer);
  }, [token]);

  const hasPermission = (permission) => {
    if (!user) return false;
    if (user.is_owner || user.is_admin) return true;
    return user.permissions?.includes(permission);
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
    token,
    signupCompany,
    signupEmployee,
    login,
    logout,
    hasPermission,
    canAccessSite,
    token,
    isAuthenticated: !!user && !!token
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export default AuthContext;
