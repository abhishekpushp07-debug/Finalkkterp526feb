import React, { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { recordForPage, resourceForPage } from '../../services/accessPolicy';
import { GlobalHistoryButton, HistoryOverlayProvider } from './GlobalHistory';
import { canVisitPage, pagePolicy } from '../../services/pagePolicies';
import { ActionAccessContext } from './ActionAccessContext';

export const AccessBoundary = ({ children }) => {
  const { user, refreshAccess } = useAuth(); const { pathname } = useLocation();
  const required = pagePolicy(pathname)?.action || 'view';
  const allowed = canVisitPage(user, pathname);
  // Server re-checks access on every request; the menu re-syncs on navigation at most every 30s (403 → at once).
  useEffect(() => { refreshAccess({ maxAgeMs: 30000 }).catch(() => {}); }, [pathname, refreshAccess]);
  if (!allowed) return <div className="py-12 text-center" role="alert" data-testid="page-access-denied"><h1 className="text-lg font-semibold" data-testid="page-access-denied-title">Access not assigned</h1><p className="text-sm text-slate-500" data-testid="page-access-denied-permission">{resourceForPage(pathname).replaceAll('.', ' · ')} · {required}</p></div>;
  return <ActionAccessContext.Provider value={{ user, pathname }}><HistoryOverlayProvider>{pathname !== '/settings/masters' && <div className="flex justify-end mb-3"><GlobalHistoryButton {...recordForPage(pathname)} /></div>}{children}</HistoryOverlayProvider></ActionAccessContext.Provider>;
};