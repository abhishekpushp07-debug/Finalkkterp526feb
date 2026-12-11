import { useEffect, useRef, useState } from 'react';

// Drill-downs open as a full page with ‹ Back (plan 11 Dec). One switch per area brings the old popup back.
// Areas: 'insights' (Company Insights + Salary KPI drill-downs), 'status' (Current Status and its site trace).
const KEY = 'drill_popup_areas';
const EVENT = 'drill-style-change';
const popupAreas = () => {
  try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; }
};

export const setDrillPopup = (area, popup) => {
  const next = popupAreas().filter(a => a !== area).concat(popup ? [area] : []);
  try { localStorage.setItem(KEY, JSON.stringify(next)); } catch { /* private mode: this visit only */ }
  window.dispatchEvent(new CustomEvent(EVENT, { detail: { area, popup } }));
};

// Phone / browser Back closes only the top drill page. Closing one by its own button takes its Back step away too.
const layers = [];
let skipPops = 0;
window.addEventListener('popstate', () => {
  if (skipPops > 0) { skipPops -= 1; return; }
  layers.pop()?.close();
});

const drop = layer => {
  const at = layers.indexOf(layer);
  if (at < 0) return;
  const steps = layers.length - at;
  const onOurStep = window.history.state?.drillId === layers[layers.length - 1].id;
  layers.splice(at);
  if (!onOurStep) return; // the user went to another screen from inside: leave that screen alone
  skipPops += 1;
  window.history.go(-steps);
};

let made = 0;
export const useDrillPage = (area, onClose, open = true) => {
  const [page, setPage] = useState(() => !popupAreas().includes(area));
  const closeRef = useRef(onClose);
  useEffect(() => { closeRef.current = onClose; });
  useEffect(() => {
    const follow = e => { if (e.detail?.area === area) setPage(!e.detail.popup); };
    window.addEventListener(EVENT, follow);
    return () => window.removeEventListener(EVENT, follow);
  }, [area]);
  useEffect(() => {
    if (!page || !open) return undefined;
    made += 1;
    const layer = { id: `drill-${made}`, close: () => closeRef.current?.() };
    window.history.pushState({ ...(window.history.state || {}), drillId: layer.id }, '');
    layers.push(layer);
    return () => drop(layer);
  }, [page, open]);
  return page;
};
