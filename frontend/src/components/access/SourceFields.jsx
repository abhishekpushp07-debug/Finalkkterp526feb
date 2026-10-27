import React, { useEffect, useState } from 'react';
import { useSite } from '../../context/SiteContext';
import { Input } from '../ui/input';
import api from '../../services/managedAxios';

export const DepositFundingField = ({ value = 'funded', onFundingChange }) => <label className="block text-sm min-w-0">Funding basis<select value={value} onChange={e => onFundingChange(e.target.value)} className="w-full min-w-0 max-w-full border rounded p-2 bg-white mt-1" data-testid="fd-funding-basis"><option value="funded" data-testid="fd-funding-funded">Funded — bank outflow</option><option value="record_only" data-testid="fd-funding-record-only">Record only — no posting</option></select></label>;

export const DepositLossField = ({ value, onLossChange }) => <label className="block text-sm">Principal loss / penalty<Input type="number" step="0.01" min="0" value={value || '0'} onChange={e => onLossChange(e.target.value)} data-testid="fd-closure-loss" /></label>;

export const EquipmentAssignmentFields = ({ form, onAssignmentChange }) => {
  const { sites } = useSite();
  return <div className="grid grid-cols-1 sm:grid-cols-2 gap-3"><label className="text-sm">Assigned site<select value={form.current_site_id || ''} onChange={e => onAssignmentChange({ ...form, current_site_id: e.target.value || null })} className="block w-full border rounded p-2 bg-white" data-testid="equipment-assignment-site"><option value="" data-testid="equipment-unassigned">Unassigned</option>{sites.map(site => <option key={site.id} value={site.id} data-testid={`equipment-site-${site.id}`}>{site.name}</option>)}</select></label><label className="text-sm">Assignment effective date<Input type="date" value={form.assignment_date || ''} onChange={e => onAssignmentChange({ ...form, assignment_date: e.target.value })} data-testid="equipment-assignment-date" /></label></div>;
};

export const EquipmentChargeField = ({ value, onEquipmentChange }) => {
  const [rows, setRows] = useState([]), [error, setError] = useState('');
  useEffect(() => { let active = true; api.get('/api/masters/equipment').then(r => { if (active) setRows(r.data.equipment || []); }).catch(() => { if (active) setError('Equipment options unavailable for this access.'); }); return () => { active = false; }; }, []);
  return <div><label className="text-sm">Equipment source<select value={value || ''} onChange={e => onEquipmentChange(e.target.value || null)} className="w-full border rounded p-2 bg-white block" data-testid="expense-equipment-source"><option value="" data-testid="expense-no-equipment">No equipment source</option>{rows.map(row => <option key={row.id} value={row.id} data-testid={`expense-equipment-${row.id}`}>{row.name}</option>)}</select></label>{error && <p className="text-xs text-amber-800" data-testid="expense-equipment-options-error">{error}</p>}</div>;
};

export const UnresolvedP2Source = () => <div role="status" className="border-l-2 border-amber-500 bg-amber-50 text-amber-950 p-3 text-sm my-3 break-words" data-testid="p2-source-unresolved">Source unresolved. Existing amounts and collections are retained. New financial postings require a validated genuine underlying transaction; a matching name or total is not sufficient evidence.</div>;