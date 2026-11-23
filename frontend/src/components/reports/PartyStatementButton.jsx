import { BACKEND_URL } from '../../services/backendUrl';
import React, { useState } from 'react';
import { Loader2, Share2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { ScopedControl } from '../access/ScopedControl';

// One tap: the party's opening → closing statement as a PDF; phones open the share sheet (WhatsApp), computers download it.
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const fileName = header => /filename="([^"]+)"/.exec(header || '')?.[1] || 'Statement.pdf';
const phone = () => window.matchMedia('(pointer: coarse)').matches;

const download = file => {
  const url = URL.createObjectURL(file);
  const link = document.createElement('a');
  link.href = url; link.download = file.name; link.click();
  URL.revokeObjectURL(url);
};

const deliver = async file => {
  if (!phone() || !navigator.canShare?.({ files: [file] })) { download(file); return 'downloaded'; }
  try { await navigator.share({ files: [file], title: file.name }); return 'shared'; }
  catch (error) {
    if (error.name === 'AbortError') return 'cancelled';
    if (error.name === 'NotAllowedError') return 'needs-tap';
    download(file); return 'downloaded';
  }
};

export const PartyStatementButton = ({ partyId, partyName, period, siteIds, testId }) => {
  const [busy, setBusy] = useState(false);
  if (!partyId) return null;
  const make = async () => {
    setBusy(true);
    try {
      const params = { ...(DAY.test(period?.from || '') ? { from_date: period.from } : {}), ...(DAY.test(period?.to || '') ? { to_date: period.to } : {}),
        ...(siteIds?.length ? { site_ids: siteIds.join(',') } : {}) };
      const response = await axios.get(`${BACKEND_URL}/api/ledgers/${partyId}/statement`,
        { params, responseType: 'blob', headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } });
      const file = new File([response.data], fileName(response.headers['content-disposition']), { type: 'application/pdf' });
      const result = await deliver(file);
      if (result === 'needs-tap') toast.success(`${partyName} statement ready`, { duration: 20000, action: { label: 'Share', onClick: () => deliver(file) } });
      if (result === 'downloaded') toast.success(`${partyName} statement downloaded`);
    } catch { toast.error('Statement could not be made'); }
    finally { setBusy(false); }
  };
  return <ScopedControl policy={{ action: 'export', permission: 'operations.ledgers.export' }} onClick={make} disabled={busy} data-testid={testId}
    title={`Share ${partyName}'s statement (opening to closing) as PDF`}
    className="inline-flex items-center gap-1.5 rounded-full border border-emerald-300 bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-800 whitespace-nowrap transition-colors hover:bg-emerald-100 disabled:opacity-60">
    {busy ? <Loader2 size={13} className="animate-spin" aria-hidden="true" /> : <Share2 size={13} aria-hidden="true" />}Statement
  </ScopedControl>;
};
