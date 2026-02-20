import React, { useEffect } from 'react';
import { X } from 'lucide-react';
import { PALETTE } from './Theme.jsx';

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
 */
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
}) => {
  const pal = palette || PALETTE[0];

  // Close on Escape
  useEffect(() => {
    if (!open) return;
    const handler = (e) => { if (e.key === 'Escape') onClose?.(); };
    document.addEventListener('keydown', handler);
    return () => document.removeEventListener('keydown', handler);
  }, [open, onClose]);

  if (!open) return null;

  const widths = { sm: 400, md: 560, lg: 720, xl: 900 };
  const width = widths[size] || widths.md;

  return (
    <div
      style={{
        position: 'fixed', inset: 0, zIndex: 10000,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        background: 'rgba(15,23,42,0.45)',
        backdropFilter: 'blur(4px)',
        padding: 16,
      }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose?.(); }}
      data-testid={`${testId}-overlay`}
    >
      <div
        style={{
          background: '#fff',
          borderRadius: 20,
          boxShadow: '0 20px 60px rgba(0,0,0,0.18), 0 8px 24px rgba(0,0,0,0.12)',
          width: '100%',
          maxWidth: width,
          maxHeight: '90vh',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          borderTop: '1.5px solid rgba(255,255,255,0.9)',
          borderBottom: `3px solid rgba(${pal.shadow},0.15)`,
        }}
        data-testid={testId}
      >
        {/* Header */}
        <div style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          padding: '16px 20px',
          background: pal.bg,
          borderBottom: `1px solid rgba(${pal.shadow},0.1)`,
          flexShrink: 0,
        }}>
          <div>
            <h2 style={{ fontSize: 15, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid={`${testId}-title`}>{title}</h2>
            {subtitle && <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{subtitle}</p>}
          </div>
          <button
            onClick={onClose}
            style={{
              padding: 8, borderRadius: 10, background: `rgba(${pal.shadow},0.08)`,
              border: `1px solid rgba(${pal.shadow},0.15)`, cursor: 'pointer',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}
            data-testid={`${testId}-close`}
          >
            <X style={{ width: 14, height: 14, color: pal.accent }} />
          </button>
        </div>

        {/* Body */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }} data-testid={`${testId}-body`}>
          {children}
        </div>

        {/* Footer */}
        {footer && (
          <div style={{
            display: 'flex', justifyContent: 'flex-end', gap: 10,
            padding: '14px 20px',
            borderTop: `1px solid rgba(${pal.shadow},0.1)`,
            background: `rgba(${pal.shadow},0.03)`,
            flexShrink: 0,
          }} data-testid={`${testId}-footer`}>
            {footer}
          </div>
        )}
      </div>
    </div>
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
