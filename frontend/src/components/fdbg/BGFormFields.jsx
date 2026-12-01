// BG form parts of the owner rules of 2026-12-01: the BG Purpose (from Data Masters) and the free FD of the BG's own site.
import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Input } from '../ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { BGLienField } from '../access/SourceFields';
import { formatCurrency } from '../../services/api';
import axios from '../../services/managedAxios';

export const purposeText = bg => (bg?.purpose_name ? `${bg.purpose_name}${bg.purpose_note ? ` · ${bg.purpose_note}` : ''}` : '—');

export const BGPurposeField = ({ purposes, value, note, required, onChange }) => {
  const picked = purposes.find(p => p.id === value);
  return (
    <div className="grid grid-cols-2 gap-3">
      <div><label className="text-xs text-slate-500 block mb-1">Purpose{required ? ' *' : ''}</label>
        <Select value={value || ''} onValueChange={v => onChange({ purpose_id: v })}>
          <SelectTrigger data-testid="bg-purpose"><SelectValue placeholder="Select..." /></SelectTrigger>
          <SelectContent>{purposes.map(p => <SelectItem key={p.id} value={p.id} data-testid={`bg-purpose-option-${p.id}`}>{p.name}</SelectItem>)}</SelectContent>
        </Select>
      </div>
      {picked?.is_others && <div><label className="text-xs text-slate-500 block mb-1">Note for Others *</label>
        <Input value={note || ''} maxLength={300} onChange={e => onChange({ purpose_note: e.target.value })} placeholder="What is this BG for?" data-testid="bg-purpose-note" /></div>}
    </div>
  );
};

export const BGFreeFdField = ({ siteId, bgId, value, lien, allowNone, onChange }) => {
  const [state, setState] = useState({ fds: [], message: null, loading: false });
  useEffect(() => {
    if (!siteId) { setState({ fds: [], message: null, loading: false }); return undefined; }
    let gone = false;
    setState(s => ({ ...s, loading: true }));
    axios.get('/api/fd-bg/free-fds', { params: { site_id: siteId, ...(bgId ? { bg_id: bgId } : {}) } })
      .then(({ data }) => { if (!gone) setState({ fds: data.fds || [], message: data.message, loading: false }); })
      .catch(err => { if (!gone) setState({ fds: [], message: err.response?.data?.detail || 'Free FDs could not be loaded', loading: false }); });
    return () => { gone = true; };
  }, [siteId, bgId]);
  if (!siteId) return <p className="text-xs text-slate-500" data-testid="bg-fd-pick-site">Linked FD *: choose the site first</p>;
  return (
    <div><label className="text-xs text-slate-500 block mb-1">Linked FD{allowNone ? '' : ' *'} <span className="text-slate-400">(same site, any bank)</span></label>
      {value && <BGLienField value={lien} onLienChange={v => onChange({ lien_amount: v })} />}
      {state.fds.length || allowNone ? (
        <Select value={value || (allowNone ? 'none' : '')} onValueChange={v => onChange({ linked_fd_id: v === 'none' ? '' : v, lien_amount: '' })}>
          <SelectTrigger data-testid="bg-linked-fd"><SelectValue placeholder={state.loading ? 'Loading…' : 'Select FD...'} /></SelectTrigger>
          <SelectContent>
            {allowNone && <SelectItem value="none" data-testid="bg-fd-option-none">None (old BG without FD)</SelectItem>}
            {state.fds.map(f => <SelectItem key={f.id} value={f.id} data-testid={`bg-fd-option-${f.id}`}>{f.fd_number} · {f.bank_name || 'Bank'} · {formatCurrency(f.principal_remaining ?? f.principal_amount)}{f.record_only ? ' · Record only' : ''}</SelectItem>)}
          </SelectContent>
        </Select>
      ) : !state.loading && (
        <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900" role="alert" data-testid="bg-no-free-fd">
          {state.message || 'Is site par koi khaali FD nahi hai. Pehle FD banaiye'} · <Link to="/fd" className="font-bold underline" data-testid="bg-no-free-fd-link">Open FD page</Link>
        </p>
      )}
    </div>
  );
};
