import React, { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { canPageAction, inferControlAction, recordForPage, resourceForPage } from '../../services/accessPolicy';
import { GlobalHistoryButton } from './GlobalHistory';
import { canVisitPage, pagePolicy } from '../../services/pagePolicies';
import { ActionAccessContext } from './ActionAccessContext';

export const AccessBoundary = ({ children }) => {
  const { user, refreshAccess } = useAuth(); const { pathname } = useLocation();
  const required = pagePolicy(pathname)?.action || 'view';
  const allowed = canVisitPage(user, pathname);
  useEffect(() => { refreshAccess().catch(() => {}); }, [pathname, refreshAccess]);
  useEffect(() => {
    const apply = () => {
      document.querySelectorAll('button,a,input[type="submit"]').forEach(el => {
        if (el.closest('[data-testid="access-control-page"], [data-testid="role-editor-dialog"]')) return;
        if (el.hasAttribute('data-access-permission')) return;
        const explicit = el.getAttribute('data-access-action');
        const action = explicit || inferControlAction(`${el.getAttribute('data-testid') || ''} ${el.getAttribute('aria-label') || ''} ${el.textContent || ''}`, el.getAttribute('type'), pathname);
        const resource = el.closest('[data-access-resource]')?.getAttribute('data-access-resource');
        const href = el.getAttribute('href');
        const hide = (href?.startsWith('/') && href !== '/login' && !canVisitPage(user, href)) || (action && !canPageAction(user, pathname, action, resource));
        if (hide && !el.hidden) { el.hidden = true; el.dataset.aclHidden = 'true'; }
        else if (!hide && el.dataset.aclHidden) { el.hidden = false; delete el.dataset.aclHidden; }
      });
    };
    apply(); const observer = new MutationObserver(apply); observer.observe(document.body, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, [user, pathname]);
  if (!allowed) return <div className="py-12 text-center" role="alert" data-testid="page-access-denied"><h1 className="text-lg font-semibold">Access not assigned</h1><p className="text-sm text-slate-500">{resourceForPage(pathname).replaceAll('.', ' · ')} · {required}</p></div>;
  return <ActionAccessContext.Provider value={{ user, pathname }}>{pathname !== '/settings/masters' && <div className="flex justify-end mb-3"><GlobalHistoryButton {...recordForPage(pathname)} /></div>}{children}</ActionAccessContext.Provider>;
};