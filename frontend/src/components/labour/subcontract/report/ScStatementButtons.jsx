import React, { useState } from 'react';
import { Download, Loader2, Share2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../../../services/managedAxios';
import { ScopedControl } from '../../../access/ScopedControl';
import { useAuth } from '../../../../context/AuthContext';
import { deliver, download, fileName } from '../../../reports/PartyStatementButton';
import { errText } from '../../lrKit';
import { readError } from '../ThekaPdfButton';

const DAY = /^\d{4}-\d{2}-\d{2}$/;
const POLICY = { action: 'export', permission: 'operations.labour_register.export' };
const canShare = () => typeof navigator !== 'undefined' && !!navigator.share && window.matchMedia('(pointer: coarse)').matches;
const pill = 'inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-bold whitespace-nowrap transition-colors duration-150 disabled:opacity-60';

// One subcontractor's statement (report's dates and sites): total paid, subcontracts, bills, full ledger with running balance.
export const ScStatementButtons = ({ partyId, partyName, period, siteIds }) => {
  const [busy, setBusy] = useState('');
  const { user, hasPermission } = useAuth();
  if (!(user?.is_owner || user?.is_super_admin || hasPermission('operations.ledgers.view'))) return null;   // the statement is the full ledger: the website's own Ledger right
  const make = async how => {
    setBusy(how);
    try {
      const params = { ...(DAY.test(period?.from || '') ? { date_from: period.from } : {}), ...(DAY.test(period?.to || '') ? { date_to: period.to } : {}),
        ...(siteIds?.length ? { site_ids: siteIds.join(',') } : {}) };
      const response = await axios.get(`/api/labour-register/subcontracts/statement/${partyId}`, { params, responseType: 'blob' });
      const file = new File([response.data], fileName(response.headers['content-disposition']), { type: 'application/pdf' });
      if (how === 'download') { download(file); toast.success(`${partyName} statement downloaded`); return; }
      const result = await deliver(file);
      if (result === 'needs-tap') toast.success(`${partyName} statement ready`, { duration: 20000, action: { label: 'Share', onClick: () => deliver(file) } });
      if (result === 'downloaded') toast.success(`${partyName} statement downloaded`);
    } catch (e) { toast.error(errText(await readError(e), 'Statement nahi ban paya. Dobara koshish kariye.')); } finally { setBusy(''); }
  };
  return (
    <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 px-4 py-2.5" data-testid={`sc-statement-${partyId}`}>
      <span className="mr-auto text-[11px] font-semibold text-slate-500">Subcontractor Statement · total paid, bills, poora ledger</span>
      <ScopedControl policy={POLICY} onClick={() => make('download')} disabled={!!busy} data-testid={`sc-statement-download-${partyId}`}
        className={`${pill} border-slate-300 bg-white text-slate-800 hover:bg-slate-100`}>
        {busy === 'download' ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}Statement PDF
      </ScopedControl>
      {canShare() && <ScopedControl policy={POLICY} onClick={() => make('share')} disabled={!!busy} data-testid={`sc-statement-share-${partyId}`}
        className={`${pill} border-emerald-300 bg-emerald-50 text-emerald-800 hover:bg-emerald-100`}>
        {busy === 'share' ? <Loader2 size={13} className="animate-spin" /> : <Share2 size={13} />}WhatsApp / Share
      </ScopedControl>}
    </div>
  );
};
