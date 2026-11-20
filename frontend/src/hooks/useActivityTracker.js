import { useEffect, useRef } from 'react';
import { useLocation } from 'react-router-dom';
import { BACKEND_URL } from '../services/backendUrl';

const IDLE_MS = 3 * 60 * 1000; // owner rule: 3 minutes without a click, key, scroll or mouse move stops the clock
const SEND_MS = 60 * 1000;
const EVENTS = ['mousedown', 'keydown', 'wheel', 'touchstart', 'mousemove', 'scroll'];

// Counts only working seconds of the open, visible tab, per screen, and reports them once a minute.
export const useActivityTracker = (enabled) => {
  const { pathname } = useLocation();
  const screen = useRef(pathname);
  screen.current = pathname;

  useEffect(() => {
    if (!enabled) return undefined;
    let lastActive = Date.now();
    let lastTick = Date.now();
    let pending = {};
    const active = () => { lastActive = Date.now(); };
    const tick = () => {
      const now = Date.now();
      const gap = now - lastTick;
      lastTick = now;
      // A long gap means the computer slept or the tab was frozen: that time is not work.
      if (document.visibilityState !== 'visible' || now - lastActive > IDLE_MS || gap > 5000) return;
      pending[screen.current] = (pending[screen.current] || 0) + gap / 1000;
    };
    const send = () => {
      const screens = Object.entries(pending).filter(([, seconds]) => seconds >= 1)
        .map(([path, seconds]) => ({ screen: path, seconds: Math.min(600, Math.round(seconds)) }));
      const token = localStorage.getItem('token');
      if (!screens.length || !token) return;
      pending = {};
      fetch(`${BACKEND_URL}/api/employee-tracking/heartbeat`, {
        method: 'POST', keepalive: true,
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ screens }),
      }).catch(() => {});
    };
    const leaving = () => { if (document.visibilityState === 'hidden') { tick(); send(); } };
    EVENTS.forEach(name => window.addEventListener(name, active, { passive: true, capture: true }));
    document.addEventListener('visibilitychange', leaving);
    window.addEventListener('pagehide', send);
    const ticker = setInterval(tick, 1000);
    const sender = setInterval(send, SEND_MS);
    return () => {
      clearInterval(ticker);
      clearInterval(sender);
      EVENTS.forEach(name => window.removeEventListener(name, active, { capture: true }));
      document.removeEventListener('visibilitychange', leaving);
      window.removeEventListener('pagehide', send);
      send();
    };
  }, [enabled]);
};
