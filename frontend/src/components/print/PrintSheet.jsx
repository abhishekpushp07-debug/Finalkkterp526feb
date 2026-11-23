import React, { useCallback, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { Printer, X } from 'lucide-react';

// The print page is the screen's own components, laid out off-screen at paper width (A4 at 96 dpi).
// While it is open, printing shows only this sheet; the phone's print screen saves it as a PDF.
const css = (pageBg, background, hide) => `
.sp-print-clip { position: fixed; left: 0; top: 0; width: 0; height: 0; overflow: hidden; }
.sp-print-paper { width: 794px; background: ${background}; }
.sp-print-paper *, .sp-print-paper *::before, .sp-print-paper *::after { animation-duration: 0s !important; animation-delay: 0s !important; transition: none !important; }
${hide.map(selector => `.sp-print-paper ${selector}`).join(', ') || '.sp-print-none'} { display: none !important; }
@media print {
  @page { size: A4 portrait; margin: 0; }
  html, body { height: auto !important; min-height: 0 !important; overflow: visible !important; background: ${pageBg} !important; }
  body.sp-printing > *:not(.sp-print-root) { display: none !important; }
  .sp-print-ui { display: none !important; }
  .sp-print-clip { position: static !important; width: auto !important; height: auto !important; overflow: visible !important; }
  .sp-print-paper { width: 100% !important; padding: 9mm 0; -webkit-box-decoration-break: clone; box-decoration-break: clone; }
  .sp-print-paper, .sp-print-paper * { -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }
  .sp-print-paper [data-print-keep], .sp-print-paper article, .sp-print-paper tr { break-inside: avoid; page-break-inside: avoid; }
  .sp-print-paper [data-print-head] { break-after: avoid; page-break-after: avoid; }
  .sp-print-paper .overflow-x-auto, .sp-print-paper [data-print-wide] { overflow: visible !important; }
}`;

const BUTTON = { height: 44, borderRadius: 12, fontSize: 14, fontWeight: 800, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', gap: 8, transition: 'opacity .15s ease' };

export const PrintSheet = ({ title, fileName, onClose, children, background = '#fff', pageBg = '#fff', hide = [], testId = 'print-sheet' }) => {
  const print = useCallback(() => window.print(), []);

  useEffect(() => {
    const before = document.title;
    document.body.classList.add('sp-printing');
    if (fileName) document.title = String(fileName).replace(/[^a-zA-Z0-9_-]+/g, '_');
    return () => { document.body.classList.remove('sp-printing'); document.title = before; };
  }, [fileName]);

  // Opens the print screen once, when fonts and layout are ready; the button stays for a second try.
  useEffect(() => {
    let alive = true;
    const timer = setTimeout(() => (document.fonts?.ready || Promise.resolve()).then(() => alive && print()), 400);
    return () => { alive = false; clearTimeout(timer); };
  }, [print]);

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  return createPortal(
    <div className="sp-print-root" data-testid={testId}>
      <style>{css(pageBg, background, hide)}</style>
      <div className="sp-print-ui" onClick={onClose} style={{ position: 'fixed', inset: 0, zIndex: 100000, background: 'rgba(15,23,42,0.55)', backdropFilter: 'blur(3px)',
        display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 16 }}>
        <div role="dialog" aria-modal="true" aria-label={`${title} print page`} onClick={e => e.stopPropagation()} data-testid={`${testId}-dialog`}
          style={{ width: 'min(420px, 100%)', background: '#fff', borderRadius: 20, padding: 20, boxShadow: '0 24px 60px rgba(15,23,42,0.35)', fontFamily: 'inherit' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{ width: 42, height: 42, borderRadius: 12, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'linear-gradient(135deg,#14b8a6,#0891b2)' }}>
              <Printer style={{ width: 20, height: 20, color: '#fff' }} />
            </span>
            <div style={{ minWidth: 0, flex: 1 }}>
              <p data-testid={`${testId}-title`} style={{ margin: 0, fontSize: 16, fontWeight: 900, color: '#0f172a', overflowWrap: 'anywhere' }}>{title}</p>
              <p style={{ margin: '2px 0 0', fontSize: 12, color: '#64748b' }}>Print page · bilkul screen jaisa</p>
            </div>
            <button type="button" onClick={onClose} aria-label="Band karo" data-testid={`${testId}-close-x`}
              style={{ width: 36, height: 36, borderRadius: 10, border: 'none', background: '#f1f5f9', cursor: 'pointer', flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <X style={{ width: 16, height: 16, color: '#64748b' }} />
            </button>
          </div>
          <p data-testid={`${testId}-help`} style={{ margin: '16px 0', fontSize: 13, lineHeight: 1.6, color: '#334155' }}>
            Print screen khul rahi hai. Wahan <b>Save as PDF</b> chuniye, file phone me aa jayegi. Print screen na khule to neeche ka button dabaiye.
          </p>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button type="button" onClick={print} data-testid={`${testId}-print`}
              style={{ ...BUTTON, flex: '1 1 180px', border: 'none', background: '#0d9488', color: '#fff' }}><Printer style={{ width: 16, height: 16 }} />Print / Save as PDF</button>
            <button type="button" onClick={onClose} data-testid={`${testId}-close`}
              style={{ ...BUTTON, flex: '1 1 110px', border: '1px solid #cbd5e1', background: '#fff', color: '#334155' }}>Band karo</button>
          </div>
        </div>
      </div>
      <div className="sp-print-clip"><div className="sp-print-paper" data-testid={`${testId}-paper`}>{children}</div></div>
    </div>,
    document.body,
  );
};
