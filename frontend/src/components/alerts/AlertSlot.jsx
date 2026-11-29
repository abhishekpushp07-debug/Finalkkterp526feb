import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';

// Steady screens: until every top alert has had its answer, their place is held (hidden) at the height they had last time (this person, this screen size); then all show together.
const SlotContext = createContext(null);
const MAX_HOLD_MS = 6000;
const keyFor = userId => `sp-alert-slot-h-${userId || 'x'}-${window.innerWidth < 768 ? 'phone' : 'wide'}`;
const readHeight = key => { try { return Number(localStorage.getItem(key)) || 0; } catch { return 0; } };
const saveHeight = (key, h) => { try { localStorage.setItem(key, String(h)); } catch { /* private mode: no hold next time */ } };

// An alert says it has its answer (or has nothing to ask).
export const useAlertAnswered = (name, answered) => {
  const done = useContext(SlotContext);
  useEffect(() => { if (answered) done?.(name); }, [done, name, answered]);
};

export const AlertSlot = ({ names, userId, children }) => {
  const box = useRef(null);
  const [hold, setHold] = useState(() => readHeight(keyFor(userId)));
  const holding = useRef(hold > 0);
  const waiting = useRef(new Set(names));
  const done = useCallback(name => {
    waiting.current.delete(name);
    if (!waiting.current.size) { holding.current = false; setHold(0); }
  }, []);
  // The screen size is read at the moment of saving: a turned phone or a resized window keeps each size's own height.
  useEffect(() => {
    const stop = setTimeout(() => { holding.current = false; setHold(0); }, MAX_HOLD_MS);
    const watch = new ResizeObserver(() => { if (!holding.current && box.current) saveHeight(keyFor(userId), box.current.offsetHeight); });
    if (box.current) watch.observe(box.current);
    return () => { clearTimeout(stop); watch.disconnect(); };
  }, [userId]);
  useEffect(() => { if (!hold && box.current) saveHeight(keyFor(userId), box.current.offsetHeight); }, [hold, userId]);
  return (
    <SlotContext.Provider value={done}>
      <div ref={box} data-testid="alert-slot" style={{ display: 'flow-root', ...(hold ? { minHeight: hold, visibility: 'hidden' } : {}) }}>{children}</div>
    </SlotContext.Provider>
  );
};
