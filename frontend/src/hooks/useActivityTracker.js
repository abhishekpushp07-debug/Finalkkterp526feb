import { useEffect, useRef } from 'react';
import { useLocation } from 'react-router-dom';
import { BACKEND_URL } from '../services/backendUrl';

const IDLE_MS = 3 * 60 * 1000; // owner rule: 3 minutes without a click, key, scroll or mouse move stops the clock
const SEND_MS = 60 * 1000;
const EVENTS = ['mousedown', 'keydown', 'wheel', 'touchstart', 'mousemove', 'scroll'];

const merge = (into, from) => { Object.entries(from).forEach(([path, s]) => { into[path] = (into[path] || 0) + s; }); };

// Counts only working seconds of the open, visible tab, per screen, and reports them once a minute.
// Seconds after the last action wait aside: they count once the person acts again, and are dropped
// when the pause reaches 3 minutes (a 3-minute pause is not work, from its first second).
// It also reports each stretch of continuous work (first action to last action), so the day's breaks are known.
export const useActivityTracker = (enabled) => {
  const { pathname } = useLocation();
  const screen = useRef(pathname);
  screen.current = pathname;

  useEffect(() => {
    if (!enabled) return undefined;
    let lastActive = Date.now();
    let lastTick = Date.now();
    let pending = {};
    let waiting = {};
    let span = null;   // the running stretch of work: [first action, last action]
    let closed = [];   // stretches that ended with a pause of 3 minutes or more, not yet reported
    const active = () => {
      const now = Date.now();
      if (span && now - span[1] < IDLE_MS) span[1] = now;
      else { if (span && span[1] > span[0]) closed.push(span); span = [now, now]; }
      lastActive = now;
      merge(pending, waiting);
      waiting = {};
    };
    const tick = () => {
      const now = Date.now();
      const gap = now - lastTick;
      lastTick = now;
      // A long gap means the computer slept or the tab was frozen: that time is not work.
      if (document.visibilityState !== 'visible' || gap > 5000) return;
      if (now - lastActive > IDLE_MS) { waiting = {}; return; }
      waiting[screen.current] = (waiting[screen.current] || 0) + gap / 1000;
    };
    const send = () => {
      const batch = pending;
      const screens = Object.entries(batch).filter(([, seconds]) => seconds >= 1)
        .map(([path, seconds]) => ({ screen: path, seconds: Math.min(600, Math.round(seconds)) }));
      const token = localStorage.getItem('token');
      if (!screens.length || !token) return;
      pending = {};
      const now = Date.now();
      const sent = closed;
      closed = [];
      const spans = [...sent, ...(span ? [span] : [])].slice(-10)
        .map(([from, to]) => ({ start_ago: Math.max(0, Math.round((now - from) / 1000)), end_ago: Math.max(0, Math.round((now - to) / 1000)) }));
      // A minute that could not reach the server is kept and goes with the next report.
      const keep = () => { merge(pending, batch); closed = [...sent, ...closed]; };
      fetch(`${BACKEND_URL}/api/employee-tracking/heartbeat`, {
        method: 'POST', keepalive: true,
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ screens, spans }),
      }).then(res => { if (res.status >= 500 || res.status === 429) keep(); }).catch(keep);
    };
    const leaving = () => {
      if (document.visibilityState !== 'hidden') return;
      tick();
      if (Date.now() - lastActive <= IDLE_MS) { merge(pending, waiting); waiting = {}; }
      send();
    };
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
