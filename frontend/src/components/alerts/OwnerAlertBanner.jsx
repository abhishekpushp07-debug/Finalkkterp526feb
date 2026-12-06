import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { DatabaseBackup, KeyRound, ShieldAlert, Scale, X } from 'lucide-react';
import axios from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { dayLabel } from '../tracking/trackingFormat';
import { useAlertAnswered } from './AlertSlot';

export const ALERTS_CHANGED = 'sitepe:owner-alerts-changed';
const BACKUP_TEXT = { failed: 'fail ho gaya', partial: 'adhura bana (sirf ek jagah save hua)', missing: 'bana hi nahi' };

const Strip = ({ icon: Icon, text, action, onOpen, onHide, testId }) => (
  <div role="alert" data-testid={testId} className="mb-4 flex flex-wrap items-center gap-3 rounded-2xl bg-red-600 px-5 py-3 text-white shadow-lg shadow-red-600/20">
    <Icon className="h-5 w-5 shrink-0" />
    <p className="min-w-0 flex-1 text-sm font-semibold" data-testid={`${testId}-text`}>{text}</p>
    <button type="button" onClick={onOpen} data-testid={`${testId}-open`} className="rounded-full bg-white px-4 py-1.5 text-sm font-bold text-red-700 transition-colors hover:bg-red-50">{action}</button>
    <button type="button" aria-label="Alert band karo" onClick={onHide} data-testid={`${testId}-dismiss`} className="tap-32 justify-center rounded-full p-1.5 transition-colors hover:bg-white/15"><X className="h-4 w-4" /></button>
  </div>
);

// Owner's red strips on every screen: a checked entry was changed, last night's backup did not come out right, or a sign-in PIN got locked.
export const OwnerAlertBanner = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const boss = Boolean(user) && !user.is_ceo && Boolean(user.is_owner || user.is_super_admin);
  const [data, setData] = useState(null);
  const [hidden, setHidden] = useState(() => sessionStorage.getItem('sitepe.owner-alert.hidden') || '');
  const [asked, setAsked] = useState(false);
  useAlertAnswered('owner', asked || !boss);

  useEffect(() => {
    if (!boss) return undefined;
    let live = true;
    const load = () => axios.get('/api/owner-alerts/summary', { _cancelGroup: 'owner-alert' }).then(res => { if (live) { setData(res.data); setAsked(true); } }).catch(() => { if (live) setAsked(true); });
    load();
    const timer = setInterval(load, 120000);
    window.addEventListener(ALERTS_CHANGED, load);
    return () => { live = false; clearInterval(timer); window.removeEventListener(ALERTS_CHANGED, load); };
  }, [boss, user?.id]);

  if (!boss || !data) return null;
  const hide = (key) => { const next = `${hidden}|${key}`; sessionStorage.setItem('sitepe.owner-alert.hidden', next); setHidden(next); };
  const changeKey = `c:${data.latest?.[0]?.id}`;
  const backupKey = `b:${data.backup?.day}`;
  const locks = data.pin_locks || [];
  const lockKey = `p:${locks[0]?.user_id}:${locks[0]?.at}`;
  const waiting = data.second_opinion;
  const waitKey = `s:${new Date().toDateString()}:${waiting?.count}`;   // back every day (and when the count changes) until decided
  const lockNames = locks.slice(0, 3).map(l => l.name || 'Ek vyakti').join(', ') + (locks.length > 3 ? ` aur ${locks.length - 3}` : '');
  const openUsers = () => { axios.post('/api/owner-alerts/pin-locks-seen').then(() => window.dispatchEvent(new Event(ALERTS_CHANGED))).catch(() => {}); navigate('/settings/users'); };
  const names = (data.latest || []).map(a => `${a.label}${a.number ? ` ${a.number}` : a.name ? ` ${a.name}` : ''} (${a.user_name || 'kisi'} ne ${a.change === 'removed' ? 'hatayi' : 'badli'})`).join(', ');
  return (
    <>
      {data.open > 0 && pathname !== '/owner-alerts' && !hidden.includes(changeKey) && (
        <Strip icon={ShieldAlert} testId="owner-red-alert" action="Dekhiye" onOpen={() => navigate('/owner-alerts')} onHide={() => hide(changeKey)}
          text={`${data.open} checked entry check hone ke baad badli gayi: ${names}${data.open > 3 ? ` aur ${data.open - 3}` : ''}`} />
      )}
      {data.backup && pathname !== '/settings/backups' && !hidden.includes(backupKey) && (
        <Strip icon={DatabaseBackup} testId="backup-red-alert" action="Backup kholiye" onOpen={() => navigate('/settings/backups')} onHide={() => hide(backupKey)}
          text={`${dayLabel(data.backup.day)} ki raat ka automatic backup ${BACKUP_TEXT[data.backup.status] || 'sahi nahi bana'}. Backup & Restore me "Back up now" dabaiye.`} />
      )}
      {waiting && pathname !== '/checking' && !hidden.includes(waitKey) && (
        <Strip icon={Scale} testId="second-opinion-red-alert" action="Checking kholiye" onOpen={() => navigate('/checking?view=flagged')} onHide={() => hide(waitKey)}
          text={`${waiting.count} entry 2nd Opinion me 2 din se zyada se ruki hai (sabse purani ${dayLabel(waiting.oldest)} se). Doosra checker Approve ya Reject kare.`} />
      )}
      {locks.length > 0 && !hidden.includes(lockKey) && (
        <Strip icon={KeyRound} testId="pin-lock-red-alert" action="Users kholiye" onOpen={openUsers} onHide={() => hide(lockKey)}
          text={`${lockNames} ka sign-in PIN ${locks[0].tries} galat try ke baad lock ho gaya (${locks[0].wait}). Agar yeh unhone khud nahi kiya, to Users me PIN reset kijiye.`} />
      )}
    </>
  );
};
