import React, { useEffect, useRef, useState } from 'react';
import { Maximize2, Minimize2 } from 'lucide-react';
import { cn } from '@/lib/utils';

// One button for every popup: the nearest [data-fs-panel] grows to the full screen and back.
export const FullscreenToggle = ({ className, style, tone = 'dark', testId = 'popup-fullscreen-toggle' }) => {
  const ref = useRef(null);
  const [full, setFull] = useState(false);
  useEffect(() => {
    const panel = ref.current?.closest('[data-fs-panel]');
    if (panel) panel.toggleAttribute('data-fullscreen', full);
  }, [full]);
  const label = full ? 'Chhota kijiye' : 'Full screen';
  return (
    <button ref={ref} type="button" onClick={e => { e.stopPropagation(); setFull(f => !f); }}
      aria-label={label} title={label} aria-pressed={full} data-testid={testId} data-fullscreen-on={full ? 'true' : 'false'}
      className={cn('fs-toggle', tone === 'light' ? 'fs-toggle-light' : 'fs-toggle-dark', className)} style={style}>
      {full ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
    </button>
  );
};
