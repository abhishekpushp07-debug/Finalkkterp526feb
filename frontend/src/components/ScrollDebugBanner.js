import { useState, useEffect, useCallback } from 'react';

function ScrollDebugBanner() {
  const [enabled, setEnabled] = useState(false);
  const [info, setInfo] = useState(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setEnabled(params.has('debugScroll'));
  }, []);

  const capture = useCallback(() => {
    if (!enabled) return;
    const cs = (el) => (el ? getComputedStyle(el) : null);
    const rootEl = document.getElementById('root');
    const mainEl = document.querySelector('main') || document.querySelector('[data-scroll-owner]');
    const overlay = document.querySelector('[data-overlay="true"]') || document.querySelector('.modal,.dialog,.overlay');

    const bodyS = cs(document.body);
    const htmlS = cs(document.documentElement);
    const rootS = cs(rootEl);
    const mainS = cs(mainEl);

    const d = {
      bodyOvY: bodyS?.overflowY,
      bodyPos: bodyS?.position,
      htmlOvY: htmlS?.overflowY,
      rootOvY: rootS?.overflowY,
      rootPos: rootS?.position,
      rootH: rootEl ? Math.round(rootEl.getBoundingClientRect().height) : '-',
      mainTag: mainEl?.tagName?.toLowerCase() || 'none',
      mainOvY: mainS?.overflowY || '-',
      mainH: mainEl ? Math.round(mainEl.getBoundingClientRect().height) : '-',
      mainScrollH: mainEl?.scrollHeight || '-',
      mainClientH: mainEl?.clientHeight || '-',
      innerH: window.innerHeight,
      docH: document.documentElement.clientHeight,
    };

    if (overlay) {
      const ovS = cs(overlay);
      d.overlay = `display:${ovS?.display} pointer:${ovS?.pointerEvents} z:${ovS?.zIndex}`;
    }

    setInfo(d);
  }, [enabled]);

  useEffect(() => {
    if (!enabled) return;
    capture();
    window.addEventListener('resize', capture);
    return () => window.removeEventListener('resize', capture);
  }, [enabled, capture]);

  if (!enabled || !info) return null;

  return (
    <div
      data-testid="scroll-debug-banner"
      style={{
        position: 'fixed',
        left: 0,
        right: 0,
        bottom: 0,
        zIndex: 999999,
        background: 'rgba(0,0,0,0.88)',
        color: '#0f0',
        fontFamily: 'monospace',
        fontSize: 11,
        lineHeight: 1.5,
        padding: '6px 10px',
        pointerEvents: 'none',
        whiteSpace: 'pre-wrap',
      }}
    >
{`body ovY:${info.bodyOvY} pos:${info.bodyPos} | html ovY:${info.htmlOvY} | root ovY:${info.rootOvY} pos:${info.rootPos} rootH:${info.rootH}
main(${info.mainTag}) ovY:${info.mainOvY} | mainH:${info.mainH} scrollH:${info.mainScrollH} clientH:${info.mainClientH}
innerH:${info.innerH} docH:${info.docH}${info.overlay ? `\noverlay: ${info.overlay}` : ''}`}
    </div>
  );
}

export default ScrollDebugBanner;
