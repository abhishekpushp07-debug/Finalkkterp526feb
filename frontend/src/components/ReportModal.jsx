import React from 'react';
import { PALETTE } from './Theme.jsx';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from './ui/dialog';
import { useDrillPage } from '../hooks/useDrillPage';
import { DrillBack, DrillStyleSwitch, drillPageProps } from './DrillPageParts';

/**
 * ReportModal — Standard modal for report-related popups.
 * Used in report pages for: drill-down details, filters, confirmations.
 *
 * Props:
 *   open:       boolean
 *   onClose:    () => void
 *   title:      string
 *   subtitle:   string (optional)
 *   palette:    PALETTE[n] (optional, default teal)
 *   size:       'sm' | 'md' | 'lg' | 'xl' (default 'md')
 *   children:   ReactNode
 *   footer:     ReactNode (optional — action buttons)
 *   testId:     string
 *   drillArea:  set for a drill-down (e.g. 'status'): opens as a full page with ‹ Back
 */
const Head = ({ pal, title, subtitle, testId, drillArea, page, onClose }) => (
  <div style={{
    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
    padding: '16px 20px',
    background: pal.bg,
    borderBottom: `1px solid rgba(${pal.shadow},0.1)`,
    flexShrink: 0,
  }}>
    <DrillBack page={page} onClose={onClose} tone="dark" testId={`${testId}-back`} />
    <div style={{ minWidth: 0, flex: 1, paddingLeft: page ? 10 : 0, paddingRight: drillArea ? 108 : 64, overflowWrap: 'anywhere' }}>
      <DialogTitle style={{ fontSize: 15, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid={`${testId}-title`}>{title}</DialogTitle>
      {subtitle && <DialogDescription data-testid={`${testId}-subtitle`} style={{ fontSize: 10, color: '#64748b', margin: '2px 0 0' }}>{subtitle}</DialogDescription>}
    </div>
    {drillArea && <div style={{ position: 'absolute', top: 12, right: page ? 16 : 80 }}><DrillStyleSwitch area={drillArea} page={page} tone="dark" testId={`${testId}-style`} /></div>}
  </div>
);

const Foot = ({ pal, testId, children }) => (
  <div style={{
    display: 'flex', justifyContent: 'flex-end', flexWrap: 'wrap', gap: 10,
    padding: '14px 20px',
    borderTop: `1px solid rgba(${pal.shadow},0.1)`,
    background: `rgba(${pal.shadow},0.03)`,
    flexShrink: 0,
  }} data-testid={`${testId}-footer`}>
    {children}
  </div>
);

const WIDTHS = { sm: 400, md: 560, lg: 720, xl: 900 };

export const ReportModal = ({
  open,
  onClose,
  title,
  subtitle,
  palette,
  size = 'md',
  children,
  footer,
  testId = 'report-modal',
  drillArea,
}) => {
  const pal = palette || PALETTE[0];
  const asPage = useDrillPage(drillArea || 'none', onClose, Boolean(open && drillArea));
  const page = asPage && Boolean(drillArea);

  if (!open) return null;

  return (
    <Dialog open={open} onOpenChange={value => { if (!value) onClose?.(); }}>
      <DialogContent
        overlayStyle={{ zIndex: 10000, background: 'rgba(15,23,42,0.45)', backdropFilter: 'blur(4px)' }}
        style={{
          zIndex: 10001,
          background: '#fff',
          borderRadius: 20,
          boxShadow: '0 20px 60px rgba(0,0,0,0.18), 0 8px 24px rgba(0,0,0,0.12)',
          width: 'calc(100vw - 32px)',
          maxWidth: WIDTHS[size] || WIDTHS.md,
          maxHeight: 'calc(100dvh - 32px)',
          display: 'flex',
          flexDirection: 'column',
          gap: 0, padding: 0, minWidth: 0,
          overflow: 'hidden',
          borderTop: '1.5px solid rgba(255,255,255,0.9)',
          borderBottom: `3px solid rgba(${pal.shadow},0.15)`,
        }}
        data-testid={testId}
        {...drillPageProps(page)}
      >
        <Head pal={pal} title={title} subtitle={subtitle} testId={testId} drillArea={drillArea} page={page} onClose={onClose} />
        <div style={{ flex: 1, minHeight: 0, minWidth: 0, overflowY: 'auto', padding: '20px', overflowWrap: 'anywhere' }} data-testid={`${testId}-body`}>
          {children}
        </div>
        {footer && <Foot pal={pal} testId={testId}>{footer}</Foot>}
      </DialogContent>
    </Dialog>
  );
};

/**
 * ReportModalBtn — Standard action button for use inside ReportModal footers.
 */
export const ReportModalBtn = ({
  label,
  onClick,
  variant = 'primary',
  palette,
  disabled = false,
  testId,
}) => {
  const pal = palette || PALETTE[0];
  const isPrimary = variant === 'primary';
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      data-testid={testId}
      style={{
        padding: '8px 18px', borderRadius: 10, fontSize: 12, fontWeight: 700,
        cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.5 : 1,
        background: isPrimary ? `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.8))` : 'transparent',
        color: isPrimary ? '#fff' : pal.accent,
        border: isPrimary ? 'none' : `1.5px solid rgba(${pal.shadow},0.3)`,
        boxShadow: isPrimary ? `0 4px 12px rgba(${pal.shadow},0.25)` : 'none',
      }}
    >
      {label}
    </button>
  );
};

export default ReportModal;
