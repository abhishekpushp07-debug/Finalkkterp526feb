// Night / Day look for this device only; never saved with company data.
import { useCallback, useEffect, useState } from 'react';

const KEY = 'sp-look';
export const LOOKS = ['night', 'day'];
export const currentLook = () => (document.documentElement.dataset.look === 'day' ? 'day' : 'night');

export const setLook = (look) => {
  const next = LOOKS.includes(look) ? look : 'night';
  document.documentElement.dataset.look = next;
  try { localStorage.setItem(KEY, next); } catch { /* private mode: look still applies for this visit */ }
  window.dispatchEvent(new Event('sp-look'));
};

export const useLook = () => {
  const [look, setState] = useState(currentLook);
  useEffect(() => {
    const sync = () => setState(currentLook());
    window.addEventListener('sp-look', sync);
    return () => window.removeEventListener('sp-look', sync);
  }, []);
  return [look, setLook];
};

// Home and Insights speak 'dark' / 'light'; same single choice underneath.
export const useHomeMode = () => {
  const [look] = useLook();
  const toggle = useCallback(() => setLook(currentLook() === 'night' ? 'day' : 'night'), []);
  return [look === 'day' ? 'light' : 'dark', toggle];
};
