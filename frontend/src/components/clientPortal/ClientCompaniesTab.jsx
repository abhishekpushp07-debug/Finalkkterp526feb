// Data Masters > Client Companies (Owner / Super Admin): the companies whose sites we build. Their portal is in Settings > Client Portal.
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Building2, Edit, Loader2, Plus, Save } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import { MasterRowActions } from '../masters/MasterRowActions';
import api from '../../services/managedAxios';
import { useClients, words } from './clientApi';

const EMPTY = { name: '', portal_name: '', contact_name: '', contact_phone: '', status: 'active' };

const ClientForm = ({ form, setForm }) => (
  <div className="grid gap-3 sm:grid-cols-2">
    <div className="space-y-2 sm:col-span-2"><Label>Client company name *</Label><Input value={form.name} maxLength={120} onChange={e => setForm({ ...form, name: e.target.value })} placeholder="Jaise: ABC Realty Pvt Ltd" data-testid="client-name" /></div>
    <div className="space-y-2 sm:col-span-2"><Label>Portal display name</Label><Input value={form.portal_name} maxLength={120} onChange={e => setForm({ ...form, portal_name: e.target.value })} placeholder="Portal ke upar yahi naam (khali = upar wala naam)" data-testid="client-portal-name" /></div>
    <div className="space-y-2"><Label>Contact person</Label><Input value={form.contact_name} maxLength={120} onChange={e => setForm({ ...form, contact_name: e.target.value })} data-testid="client-contact-name" /></div>
    <div className="space-y-2"><Label>Contact phone</Label><Input value={form.contact_phone} maxLength={20} inputMode="tel" onChange={e => setForm({ ...form, contact_phone: e.target.value })} data-testid="client-contact-phone" /></div>
    <div className="space-y-2"><Label>Status</Label>
      <Select value={form.status} onValueChange={v => setForm({ ...form, status: v })}>
        <SelectTrigger data-testid="client-status"><SelectValue /></SelectTrigger>
        <SelectContent><SelectItem value="active" data-testid="client-status-active">Active</SelectItem><SelectItem value="inactive" data-testid="client-status-inactive">Closed (portal band)</SelectItem></SelectContent>
      </Select>
    </div>
  </div>
);

export const ClientCompaniesTab = () => {
  const { clients, loaded, reload } = useClients();
  const [form, setForm] = useState(EMPTY);
  const [editing, setEditing] = useState(null);
  const [open, setOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const openNew = () => { setEditing(null); setForm(EMPTY); setOpen(true); };
  const openEdit = row => { setEditing(row); setForm({ ...EMPTY, ...row }); setOpen(true); };
  const save = async () => {
    if (form.name.trim().length < 2) { toast.error('Client company ka naam likhiye'); return; }
    setSaving(true);
    const body = { name: form.name, portal_name: form.portal_name || '', contact_name: form.contact_name || '', contact_phone: form.contact_phone || '', status: form.status };
    try {
      const res = editing ? await api.put(`/api/client-portal/clients/${editing.id}`, body) : await api.post('/api/client-portal/clients', body);
      toast.success(res.data?.message || 'Saved'); setOpen(false); reload();
    } catch (e) { toast.error(words(e, 'Save nahi hua')); } finally { setSaving(false); }
  };
  return (
    <div className="space-y-4" data-testid="client-companies-tab">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-slate-700" data-testid="client-companies-count">{clients.length} Client Companies</p>
          <p className="text-xs text-slate-500">Site ya Individual par client lagaiye (Sites / Parties form). Portal: <Link to="/settings/client-portal" className="font-bold text-teal-700 underline" data-testid="client-companies-portal-link">Settings → Client Portal</Link></p>
        </div>
        <Button onClick={openNew} size="sm" className="btn-glossy-primary" data-testid="new-client-company-btn"><Plus className="mr-1 h-4 w-4" />Add Client Company</Button>
      </div>
      {!loaded ? <div className="flex h-32 items-center justify-center"><Loader2 className="h-8 w-8 animate-spin text-sky-500" /></div> : (
        <div className="overflow-x-auto">
          <table className="table-glossy w-full" data-testid="client-companies-table">
            <thead><tr><th>#</th><th>Client company</th><th>Portal name</th><th>Contact</th><th>Sites</th><th>Individuals</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{clients.map((row, i) => (
              <tr key={row.id} data-testid={`client-company-row-${row.id}`}>
                <td className="text-slate-500">{i + 1}</td>
                <td className="font-medium text-slate-800"><Building2 className="mr-1.5 inline h-3.5 w-3.5 text-indigo-500" />{row.name}</td>
                <td className="text-slate-600">{row.portal_name}</td>
                <td className="text-xs text-slate-600">{[row.contact_name, row.contact_phone].filter(Boolean).join(' · ') || '—'}</td>
                <td data-testid={`client-company-sites-${row.id}`}>{row.sites ?? 0}</td>
                <td data-testid={`client-company-individuals-${row.id}`}>{row.individuals ?? 0}</td>
                <td><span className={`rounded px-2 py-0.5 text-[11px] font-bold ${row.status === 'active' ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>{row.status === 'active' ? 'Active' : 'Closed'}</span></td>
                <td className="whitespace-nowrap">
                  <Button size="sm" variant="ghost" aria-label="Edit client company" data-testid={`edit-client-company-${row.id}`} onClick={() => openEdit(row)}><Edit className="h-4 w-4" /></Button>
                  <MasterRowActions module="client_companies" record={row} name={row.name} canDelete deletePath={`/api/client-portal/clients/${row.id}`}
                    inUse={(row.sites || row.individuals) ? `${row.sites || 0} site aur ${row.individuals || 0} Individual is client se jude hain. Pehle unse client hatao.` : ''} onDeleted={reload} testId={`client-company-${row.id}`} />
                </td>
              </tr>
            ))}</tbody>
          </table>
          {!clients.length && <p className="py-8 text-center text-sm text-slate-500" data-testid="client-companies-empty">Abhi koi client company nahi.</p>}
        </div>
      )}
      <ReportModal open={open} onClose={() => setOpen(false)} title={editing ? 'Edit Client Company' : 'New Client Company'} palette={PALETTE[0]} size="md" testId="client-company-dialog">
        <ClientForm form={form} setForm={setForm} />
        <div className="flex justify-end gap-3 pt-4">
          <Button variant="outline" onClick={() => setOpen(false)} data-testid="client-company-cancel">Cancel</Button>
          <Button onClick={save} disabled={saving} className="btn-glossy-primary" data-testid="client-company-save">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-2 h-4 w-4" />{editing ? 'Update' : 'Create'}</>}
          </Button>
        </div>
      </ReportModal>
    </div>
  );
};
