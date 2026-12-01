// Data Masters > BG Purposes: the list a new BG picks its purpose from. "Others" always stays (it needs a note on the BG).
import React, { useCallback, useEffect, useState } from 'react';
import { Edit, Loader2, Plus, Save, Shield } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import { MasterRowActions } from './MasterRowActions';
import axios from '../../services/managedAxios';

const API = '/api/masters/bg-purposes';

export const BGPurposesTab = ({ hasPermission }) => {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(null);
  const [name, setName] = useState('');
  const [saving, setSaving] = useState(false);
  const [open, setOpen] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try { setRows((await axios.get(API)).data.purposes || []); } catch { toast.error('BG Purposes could not be loaded'); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const openNew = () => { setEditing(null); setName(''); setOpen(true); };
  const openEdit = row => { setEditing(row); setName(row.name); setOpen(true); };
  const save = async () => {
    if (!name.trim()) { toast.error('Write the purpose name'); return; }
    setSaving(true);
    try {
      const res = editing ? await axios.put(`${API}/${editing.id}`, { name }) : await axios.post(API, { name });
      toast.success(res.data?.message || 'Saved'); setOpen(false); load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Save failed'); }
    finally { setSaving(false); }
  };

  return (
    <div className="space-y-4" data-testid="bg-purposes-tab">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-slate-700" data-testid="bg-purposes-count">{rows.length} BG Purposes</p>
          <p className="text-xs text-slate-500">A new BG must choose one. "Others" needs a short note on the BG and is never deleted.</p>
        </div>
        {hasPermission('masters.bg_purpose.create') && <Button onClick={openNew} size="sm" className="btn-glossy-primary" data-access-permission="masters.bg_purpose.create" data-testid="new-bg-purpose-btn"><Plus className="w-4 h-4 mr-1" />Add Purpose</Button>}
      </div>
      {loading ? <div className="flex items-center justify-center h-32"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div> : (
        <div className="overflow-x-auto">
          <table className="w-full table-glossy" data-testid="bg-purposes-table">
            <thead><tr><th>#</th><th>Purpose</th><th>Actions</th></tr></thead>
            <tbody>{rows.map((row, i) => (
              <tr key={row.id} data-testid={`bg-purpose-row-${row.id}`}>
                <td className="text-slate-500">{i + 1}</td>
                <td className="font-medium text-slate-800"><Shield className="mr-1.5 inline h-3.5 w-3.5 text-violet-500" />{row.name}{row.is_others && <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-bold text-slate-600">NOTE NEEDED · ALWAYS STAYS</span>}</td>
                <td className="whitespace-nowrap">
                  {hasPermission('masters.bg_purpose.edit') && !row.is_others && <Button size="sm" variant="ghost" data-access-permission="masters.bg_purpose.edit" aria-label="Edit BG purpose" data-testid={`edit-bg-purpose-${row.id}`} onClick={() => openEdit(row)}><Edit className="w-4 h-4" /></Button>}
                  <MasterRowActions module="bg_purposes" record={row} name={row.name} permission="masters.bg_purpose.delete" canDelete={hasPermission('masters.bg_purpose.delete')}
                    deletePath={`${API}/${row.id}`} lockedReason={row.is_others ? 'Others is never deleted' : ''} onDeleted={load} testId={`bg-purpose-${row.id}`} />
                </td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      <ReportModal open={open} onClose={() => setOpen(false)} title={editing ? 'Edit BG Purpose' : 'New BG Purpose'} palette={PALETTE[0]} size="sm" testId="bg-purpose-dialog">
        <div className="space-y-2"><Label>Purpose name *</Label><Input value={name} maxLength={80} onChange={e => setName(e.target.value)} placeholder="Jaise: Bid Security" data-testid="bg-purpose-name" /></div>
        {editing && <p className="mt-2 text-xs text-slate-500">Old BGs keep the name they were saved with.</p>}
        <div className="flex justify-end gap-3 pt-4">
          <Button variant="outline" onClick={() => setOpen(false)} data-testid="bg-purpose-cancel">Cancel</Button>
          <Button onClick={save} disabled={saving} className="btn-glossy-primary" data-access-permission={editing ? 'masters.bg_purpose.edit' : 'masters.bg_purpose.create'} data-testid="bg-purpose-save">
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editing ? 'Update' : 'Create'}</>}
          </Button>
        </div>
      </ReportModal>
    </div>
  );
};
