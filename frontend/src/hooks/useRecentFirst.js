import { useCallback, useEffect, useState } from 'react';

// "Recent First" per screen, remembered on this device. Display order only.
// startOn: the screen already shows the newest first (its old order), so the button starts pressed.
// Every part of a screen using the same name follows one press (the event below).
const keyOf = screen => `recent_first:${screen}`;
const EVENT = 'recent-first-change';
const read = (screen, startOn) => {
  try { const saved = localStorage.getItem(keyOf(screen)); return saved === null ? startOn : saved === '1'; } catch { return startOn; }
};

export const useRecentFirst = (screen, startOn = false) => {
  const [on, setOn] = useState(() => read(screen, startOn));
  useEffect(() => {
    const follow = e => { if (e.detail?.screen === screen) setOn(e.detail.on); };
    window.addEventListener(EVENT, follow);
    return () => window.removeEventListener(EVENT, follow);
  }, [screen]);
  const toggle = useCallback(() => {
    const next = !on;
    try { localStorage.setItem(keyOf(screen), next ? '1' : '0'); } catch { /* private mode: this visit only */ }
    setOn(next);
    window.dispatchEvent(new CustomEvent(EVENT, { detail: { screen, on: next } }));
  }, [screen, on]);
  return [on, toggle];
};

// Newest date on top (same date: the later row first); a list already newest first stays exactly as it is.
// key = the row's date field; no key = the rows turned over.
export const recentOrder = (rows, on, key) => {
  const list = rows || [];
  if (!on) return list;
  const day = row => String(row?.[key] ?? '');
  if (key && list.every((row, i) => i === 0 || day(list[i - 1]) >= day(row))) return list;
  const turned = [...list].reverse();
  return key ? turned.sort((a, b) => (day(a) < day(b) ? 1 : day(a) > day(b) ? -1 : 0)) : turned;
};
