import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarClock, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';

// Plan 12 Dec A4: staff without a joining date count from the month they were added; the owner is told so he can fill the date.
// R-BUG-357: the first 3 names, and every name on a tap.
const NoJoiningLine = ({ info }) => {
  const [all, setAll] = useState(false);
  const names = info.no_joining_names || [];
  return (
    <p className="mt-1 text-xs text-amber-800" data-testid="salary-no-joining">
      {info.no_joining} staff ki joining date nahi hai ({(all ? names : names.slice(0, 3)).join(', ')}
      {names.length > 3 && (
        <button type="button" onClick={() => setAll(v => !v)} className="ml-1 font-semibold underline underline-offset-2" data-testid="salary-no-joining-toggle">
          {all ? 'kam dikhaiye' : `+${names.length - 3} aur`}
        </button>
      )}): unki slip us mahine se banti hai jab unhe joda gaya. Staff Master me date bhariye.
    </p>
  );
};

// Plan 12 Dec B1: a Daily staff member with no haazri marked gets no slip; the banner names them and opens the Haazri grid.
const NoHaazriLine = ({ info }) => (
  <p className="mt-1 text-xs text-amber-800" data-testid="salary-no-haazri">
    {info.no_haazri} Daily staff ki haazri missing ({(info.no_haazri_names || []).slice(0, 3).join(', ')}{info.no_haazri > 3 ? ' …' : ''}): unki slip nahi banegi.{' '}
    <Link to={`/salary/haazri?month=${info.month}`} className="font-semibold underline underline-offset-2" data-testid="salary-no-haazri-open">Haazri bhariye</Link>
  </p>
);

const NoJoining = ({ info }) => (
  <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50/60 px-4 py-2" role="status" data-testid="salary-no-joining-banner">
    {info.no_joining > 0 && <NoJoiningLine info={info} />}
    {info.no_haazri > 0 && <NoHaazriLine info={info} />}
  </div>
);

// Salary home: last month's slips that are still not made (a missed night, or a month before the automatic run). "Abhi banaiye" makes only those.
export const MissingSlipsBanner = ({ api, onMade }) => {
  const [info, setInfo] = useState(null);
  const [making, setMaking] = useState(false);
  const load = useCallback(() => { api.get('/api/salary-v2/auto/missing').then(r => setInfo(r.data)).catch(() => setInfo(null)); }, [api]);
  useEffect(() => { load(); }, [load]);

  const make = async () => {
    setMaking(true);
    try {
      const r = await api.post('/api/salary-v2/auto/make', { month: info.month });
      toast.success(r.data.message);
      (r.data.failed || []).slice(0, 3).forEach(f => toast.error(`${f.staff}: ${f.reason}`));
      load();
      onMade?.();
    } catch (e) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Slips nahi ban saki'); }
    finally { setMaking(false); }
  };

  if (!info?.missing && !info?.no_joining && !info?.no_haazri) return null;
  if (!info.missing) return <NoJoining info={info} />;
  return (
    <div className="mt-4 flex flex-wrap items-center gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-900" role="status" data-testid="salary-missing-banner">
      <CalendarClock className="h-5 w-5 shrink-0" />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold" data-testid="salary-missing-text">{info.label} ki {info.missing} slips abhi nahi bani</p>
        <p className="truncate text-xs text-amber-800">{info.names.join(', ')}{info.missing > info.names.length ? ' …' : ''}</p>
        {info.no_joining > 0 && <NoJoiningLine info={info} />}
        {info.no_haazri > 0 && <NoHaazriLine info={info} />}
      </div>
      <Button onClick={make} disabled={making} className="bg-amber-600 hover:bg-amber-700" data-access-permission="finance.salary.create" data-testid="salary-missing-make">
        {making && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Abhi banaiye
      </Button>
    </div>
  );
};
