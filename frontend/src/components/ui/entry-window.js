// Owner 2026-12-16: the days an entry may carry for the signed-in person (GET /api/auth/entry-window), asked once per sign-in and India day.
import { useEffect, useState } from 'react';
import axios from '../../services/managedAxios';
import { todayIST } from '../../utils/istDate';

let known = null;

// kept per sign-in: another person on the same browser asks again (an Owner never gets a staff member's window)
const mine = () => (known && known.token === localStorage.getItem('token') && known.today === todayIST() ? known : null);

// India midnight (UTC+5:30) comes in this many ms (a little after, so the new day is surely there)
const toMidnight = () => 86400000 - ((Date.now() + 19800000) % 86400000) + 500;

// a form left open past midnight (India time) asks again, so "Aaj" is the new day: at midnight itself (R-BUG-525), every minute,
// and when the tab comes back (a sleeping tab's timers wait)
function useIndiaDay() {
  const [day, setDay] = useState(todayIST);
  useEffect(() => {
    const tick = () => setDay(todayIST());
    const timer = setInterval(tick, 60000), midnight = setTimeout(tick, toMidnight());
    document.addEventListener('visibilitychange', tick);
    return () => { clearInterval(timer); clearTimeout(midnight); document.removeEventListener('visibilitychange', tick); };
  }, [day]);
  return day;
}

export function useEntryWindow() {
  const day = useIndiaDay();
  const [win, setWin] = useState(mine);
  useEffect(() => {
    if (mine()) { setWin(known); return undefined; }
    let live = true;
    const token = localStorage.getItem('token');
    axios.get('/api/auth/entry-window').then(r => { known = { ...r.data, token }; if (live) setWin(known); }).catch(() => {});
    return () => { live = false; };
  }, [day]);
  return win && win.today === day ? win : null;
}
