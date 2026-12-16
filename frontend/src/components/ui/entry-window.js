// Owner 2026-12-16: the days an entry may carry for the signed-in person (GET /api/auth/entry-window), asked once per sign-in and India day.
import { useEffect, useState } from 'react';
import axios from '../../services/managedAxios';
import { todayIST } from '../../utils/istDate';

let known = null;

// kept per sign-in: another person on the same browser asks again (an Owner never gets a staff member's window)
const mine = () => (known && known.token === localStorage.getItem('token') && known.today === todayIST() ? known : null);

// a form left open past midnight (India time) asks again, so "Aaj" is the new day
function useIndiaDay() {
  const [day, setDay] = useState(todayIST);
  useEffect(() => { const timer = setInterval(() => setDay(todayIST()), 60000); return () => clearInterval(timer); }, []);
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
