import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ChevronRight, BarChart3 } from 'lucide-react';
import { PALETTE, FloatCard, PageWrapperWide } from './Theme.jsx';

/**
 * ReportShell — Universal wrapper for every individual report page.
 * All report pages MUST use this wrapper (enforced by report_shell_guard.py).
 *
 * Props:
 *   title:        string — Report category title ("Expense Reports")
 *   subtitle:     string — Short description
 *   icon:         Lucide icon component
 *   palette:      PALETTE[n] object {bg, accent, shadow}
 *   breadcrumbs:  string[] — ["Reports", "Expense Reports"]
 *   onBack:       () => void — Back button handler (default: navigate to /reports/hub)
 *   actions:      ReactNode — Export buttons etc. (optional)
 *   testId:       string — data-testid for page root
 *   children:     ReactNode — report content
 */
export const ReportShell = ({
  title,
  subtitle,
  icon: Icon = BarChart3,
  palette,
  breadcrumbs = [],
  onBack,
  actions,
  testId,
  children,
  inset = false,
  wide = false,
  'data-testid': suppliedTestId,
}) => {
  const navigate = useNavigate();
  const pal = palette || PALETTE[0];

  const handleBack = () => {
    if (onBack) { onBack(); return; }
    navigate('/reports/hub');
  };

  return (
    <PageWrapperWide inset={inset} wide={wide} data-testid={suppliedTestId || testId || 'report-shell'}>

      {/* ── Breadcrumbs (only if more than 1 crumb) ─────────────────────── */}
      {breadcrumbs.length > 1 && (
        <nav style={{ display: 'flex', alignItems: 'center', gap: 4, marginBottom: 8, fontSize: 11, color: '#94a3b8' }} aria-label="breadcrumb">
          {breadcrumbs.map((crumb, i) => (
            <React.Fragment key={i}>
              {i > 0 && <ChevronRight style={{ width: 10, height: 10 }} />}
              <span style={{ color: i === breadcrumbs.length - 1 ? pal.accent : '#94a3b8', fontWeight: i === breadcrumbs.length - 1 ? 700 : 400 }}>{crumb}</span>
            </React.Fragment>
          ))}
        </nav>
      )}

      {/* ── Page Header ─────────────────────────────────────────────────── */}
      <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow} data-testid="report-shell-header">
        <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button
              onClick={handleBack}
              style={{ padding: 8, borderRadius: 10, background: `rgba(${pal.shadow},0.08)`, border: `1px solid rgba(${pal.shadow},0.15)`, cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
              data-testid="report-back-btn"
              title="Back to Reports Hub"
            >
              <ArrowLeft style={{ width: 14, height: 14, color: pal.accent }} />
            </button>
            <div style={{ width: 42, height: 42, borderRadius: 12, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 14px rgba(${pal.shadow},0.3)` }}>
              <Icon style={{ width: 18, height: 18, color: '#fff' }} />
            </div>
            <div>
              <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="report-shell-title">{title}</h1>
              {subtitle && <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{subtitle}</p>}
            </div>
          </div>
          {actions && <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>{actions}</div>}
        </div>
      </FloatCard>

      {/* ── Report Content (home grid + filter + data) ───────────────────── */}
      {children}

    </PageWrapperWide>
  );
};

/**
 * ReportHomeGrid — Standard card grid for report selection (home view).
 * Used on the "select a report" screen of each report page.
 *
 * Props:
 *   reports: [{id, name, description}]
 *   onSelect: (report) => void
 *   testIdPrefix: string
 */
export const ReportHomeGrid = ({ reports = [], onSelect, testIdPrefix = 'report' }) => (
  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 14 }} data-testid={`${testIdPrefix}-home-grid`}>
    {reports.map((rpt, i) => {
      const pal = PALETTE[i % PALETTE.length];
      return (
        <FloatCard key={rpt.id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow}
          onClick={() => onSelect(rpt)} data-testid={`${testIdPrefix}-card-${rpt.id}`}>
          <div style={{ padding: '14px 16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
              <span style={{ fontSize: rpt.code ? 11 : 9, fontWeight: rpt.code ? 800 : 400, fontFamily: 'monospace', color: rpt.code ? '#334155' : '#94a3b8' }} data-testid={`${testIdPrefix}-code-${rpt.id}`}>{rpt.code || `#${rpt.id}`}</span>
              <ChevronRight style={{ width: 14, height: 14, color: pal.accent }} />
            </div>
            <h3 style={{ fontSize: 13, fontWeight: 800, color: '#0f172a', margin: '0 0 4px' }}>{rpt.name}</h3>
            <p style={{ fontSize: 10, color: '#94a3b8', margin: 0, lineHeight: 1.4 }}>{rpt.description}</p>
          </div>
        </FloatCard>
      );
    })}
  </div>
);

/**
 * ReportDetailHeader — Sub-header shown when a specific report is selected.
 *
 * Props:
 *   reportName: string
 *   reportDesc: string
 *   palette: PALETTE[n]
 *   onBack: () => void — back to home grid
 *   actions: ReactNode — export buttons
 */
export const ReportDetailHeader = ({ reportName, reportDesc, palette, onBack, actions, icon: Icon = BarChart3 }) => {
  const pal = palette || PALETTE[0];
  return (
    <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow} data-testid="report-detail-header">
      <div style={{ padding: '14px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <button onClick={onBack} style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', cursor: 'pointer' }} data-testid="report-detail-back-btn">
            <ArrowLeft style={{ width: 14, height: 14, color: '#64748b' }} />
          </button>
          <div style={{ width: 36, height: 36, borderRadius: 10, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Icon style={{ width: 16, height: 16, color: '#fff' }} />
          </div>
          <div>
            <h2 style={{ fontSize: 14, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="report-detail-name">{reportName}</h2>
            {reportDesc && <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>{reportDesc}</p>}
          </div>
        </div>
        {actions && <div style={{ display: 'flex', gap: 8 }}>{actions}</div>}
      </div>
    </FloatCard>
  );
};

/**
 * ReportLoadingState — Standard loading indicator for reports.
 */
export const ReportLoadingState = ({ palette }) => {
  const pal = palette || PALETTE[0];
  return (
    <div style={{ display: 'flex', justifyContent: 'center', padding: '64px 0' }}>
      <div style={{ width: 32, height: 32, borderRadius: '50%', border: `3px solid rgba(${pal.shadow},0.2)`, borderTopColor: pal.accent, animation: 'spin 0.8s linear infinite' }} />
    </div>
  );
};

/**
 * ReportEmptyState — Standard empty state for reports.
 */
export const ReportEmptyState = ({ palette, message = 'Select a report above' }) => {
  const pal = palette || PALETTE[0];
  return (
    <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
      <div style={{ padding: '48px 20px', textAlign: 'center' }}>
        <div style={{ width: 52, height: 52, borderRadius: 14, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 14px', opacity: 0.6 }}>
          <BarChart3 style={{ width: 24, height: 24, color: '#fff' }} />
        </div>
        <p style={{ fontSize: 13, color: '#94a3b8', margin: 0, fontWeight: 500 }}>{message}</p>
      </div>
    </FloatCard>
  );
};

/**
 * ExportButton — Standard export button used in report actions.
 */
export const ReportExportBtn = ({ format = 'excel', onClick, disabled = false }) => (
  <button onClick={onClick} disabled={disabled}
    style={{
      display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px',
      fontSize: 11, fontWeight: 700, borderRadius: 10, cursor: disabled ? 'not-allowed' : 'pointer',
      opacity: disabled ? 0.5 : 1, border: 'none',
      background: format === 'excel' ? 'rgba(5,150,105,0.08)' : 'rgba(124,58,237,0.08)',
      color: format === 'excel' ? '#059669' : '#7c3aed',
    }}
    data-testid={`export-${format}-btn`}
  >
    {format === 'excel' ? '↓ Excel' : '↓ PDF'}
  </button>
);
