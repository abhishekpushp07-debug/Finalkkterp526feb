import React, { useCallback, useEffect, useState } from 'react';
import { CalendarClock, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';

// Salary home: last month's slips that are still not made (a missed night, or a month before the automatic run). "Abhi banaiye" makes only those.
export const MissingSlipsBanner = ({ api }) => {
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
    } catch (e) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Slips nahi ban saki'); }
    finally { setMaking(false); }
  };

  if (!info?.missing) return null;
  return (
    <div className="mt-4 flex flex-wrap items-center gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-900" role="status" data-testid="salary-missing-banner">
      <CalendarClock className="h-5 w-5 shrink-0" />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold" data-testid="salary-missing-text">{info.label} ki {info.missing} slips abhi nahi bani</p>
        <p className="truncate text-xs text-amber-800">{info.names.join(', ')}{info.missing > info.names.length ? ' …' : ''}</p>
      </div>
      <Button onClick={make} disabled={making} className="bg-amber-600 hover:bg-amber-700" data-access-permission="finance.salary.create" data-testid="salary-missing-make">
        {making && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Abhi banaiye
      </Button>
    </div>
  );
};
