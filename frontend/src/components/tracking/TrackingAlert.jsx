import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, X } from 'lucide-react';
import axios from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { dayLabel, duration, lastWorkingDay } from './trackingFormat';
import { useAlertAnswered } from '../alerts/AlertSlot';

// Red alert at the top of every screen: the last working day (never a Sunday) was under 7 hours.
export const TrackingAlert = () => {
  const { user, hasPermission } = useAuth();
  const navigate = useNavigate();
  const canTeam = Boolean(user) && hasPermission('admin.employee_tracking.view');
  const tracked = Boolean(user) && !user.is_owner && !user.is_ceo;
  const day = lastWorkingDay();
  const key = `sitepe.tracking-alert.${user?.id}.${day}`;
  const [hidden, setHidden] = useState(() => sessionStorage.getItem(key) === '1');
  const [alert, setAlert] = useState(null);
  const [asked, setAsked] = useState(false);
  useAlertAnswered('tracking', asked || !user || hidden || (!canTeam && !tracked));

  useEffect(() => {
    if (!user || hidden || (!canTeam && !tracked)) return undefined;
    let live = true;
    const url = canTeam ? '/api/employee-tracking/summary' : '/api/employee-tracking/me';
    axios.get(url, { params: { date_from: day, date_to: day }, _cancelGroup: 'tracking-alert' }).then(res => {
      if (!live) return;
      setAsked(true);
      if (canTeam) {
        // Who worked but stayed short comes first, then who did not work at all.
        const secondsOn = e => e.days.find(d => d.date === day)?.seconds || 0;
        const late = (res.data.employees || []).filter(e => e.days.some(d => d.date === day && d.alert))
          .sort((a, b) => (secondsOn(a) === 0) - (secondsOn(b) === 0) || secondsOn(b) - secondsOn(a));
        setAlert(late.length ? { team: late } : null);
      } else {
        const mine = res.data.employee?.days?.find(d => d.date === day);
        setAlert(mine?.alert ? { me: mine } : null);
      }
    }).catch(() => { if (live) setAsked(true); });
    return () => { live = false; };
  }, [user?.id, canTeam, tracked, day, hidden]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!alert || hidden) return null;
  const dismiss = () => { sessionStorage.setItem(key, '1'); setHidden(true); };
  const names = alert.team?.slice(0, 3).map(e => `${e.name} (${duration(e.days.find(d => d.date === day)?.seconds)})`).join(', ');
  const text = alert.team
    ? `${dayLabel(day)}: ${alert.team.length} employee 7 ghante se kam rahe: ${names}${alert.team.length > 3 ? ` aur ${alert.team.length - 3}` : ''}`
    : `${dayLabel(day)} ko aapka kaam ka samay ${duration(alert.me.seconds)} raha. Yeh 7 ghante se kam hai.`;
  return (
    <div role="alert" data-testid="tracking-red-alert" className="mb-4 flex flex-wrap items-center gap-3 rounded-2xl bg-red-600 px-5 py-3 text-white shadow-lg shadow-red-600/20">
      <AlertTriangle className="h-5 w-5 shrink-0" />
      <p className="min-w-0 flex-1 text-sm font-semibold" data-testid="tracking-red-alert-text">{text}</p>
      <button type="button" onClick={() => navigate('/employee-tracking')} data-testid="tracking-red-alert-open" className="rounded-full bg-white px-4 py-1.5 text-sm font-bold text-red-700 transition-colors hover:bg-red-50">Dekhiye</button>
      <button type="button" aria-label="Alert band karo" onClick={dismiss} data-testid="tracking-red-alert-dismiss" className="tap-32 justify-center rounded-full p-1.5 transition-colors hover:bg-white/15"><X className="h-4 w-4" /></button>
    </div>
  );
};
