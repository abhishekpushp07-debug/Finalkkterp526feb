// Add / edit one site work. Only the name is needed; planned quantity + unit go together; "Above plan" says what a
// measured quantity above the plan does later in the Labour Register (owner rule: everything optional, everything possible).
import React, { useEffect, useState } from 'react';
import { Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import axios from '../../services/managedAxios';

export const OVER_PLAN = { warn: 'Warn only', block: 'Stop the entry', none: 'Nothing' };
const FIELD = 'h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm';

export const SiteWorkForm = ({ siteId, work, onClose, onSaved }) => {
  const [units, setUnits] = useState([]);
  const [saving, setSaving] = useState(false);
  const [f, setF] = useState({ name: work?.name || '', planned_qty: work?.planned_qty ?? '', unit_id: work?.unit_id || '', over_plan: work?.over_plan || 'warn',
    note: work?.note || '', status: work?.status || 'active' });
  const set = (key, value) => setF(p => ({ ...p, [key]: value }));
  useEffect(() => { axios.get('/api/masters/units').then(r => setUnits((Array.isArray(r.data) ? r.data : r.data.units || []).filter(u => u.status !== 'inactive'))).catch(() => setUnits([])); }, []);

  const save = async () => {
    if (!f.name.trim()) { toast.error('Kaam ka naam likhiye'); return; }
    const plan = f.planned_qty === '' ? null : Number(f.planned_qty);
    if ((plan === null) !== !f.unit_id) { toast.error('Plan ki matra aur unit dono bhariye (ya dono khaali chhodiye)'); return; }
    const body = { name: f.name, planned_qty: plan, unit_id: f.unit_id || null, over_plan: f.over_plan, note: f.note };
    setSaving(true);
    try {
      const res = work ? await axios.put(`/api/masters/site-works/${work.id}`, { ...body, status: f.status }) : await axios.post('/api/masters/site-works', { ...body, site_id: siteId });
      toast.success(res.data?.message || 'Saved'); onSaved();
    } catch (e) { toast.error(e.response?.data?.detail || 'Save failed'); }
    finally { setSaving(false); }
  };

  return (
    <ReportModal open onClose={onClose} title={work ? 'Edit work' : 'New work'} palette={PALETTE[0]} size="sm" testId="site-work-dialog">
      <div className="space-y-3">
        <div className="space-y-1"><Label>Work name *</Label><Input value={f.name} maxLength={120} onChange={e => set('name', e.target.value)} placeholder="Jaise: Foundation, 4th Floor" data-testid="site-work-name" /></div>
        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1"><Label>Planned quantity</Label><Input type="number" min="0" step="any" value={f.planned_qty} onChange={e => set('planned_qty', e.target.value)} placeholder="Jaise 4500" data-testid="site-work-qty" /></div>
          <div className="space-y-1"><Label>Unit</Label>
            <select className={FIELD} value={f.unit_id} onChange={e => set('unit_id', e.target.value)} data-testid="site-work-unit">
              <option value="">—</option>{units.map(u => <option key={u.id} value={u.id}>{u.symbol}{u.name && u.name !== u.symbol ? ` · ${u.name}` : ''}</option>)}
              {work?.unit_id && units.length > 0 && !units.some(u => u.id === work.unit_id) && <option value={work.unit_id}>{work.unit_symbol || 'Saved unit'} (no longer in Units)</option>}
            </select></div>
        </div>
        <div className="space-y-1"><Label>Measured above plan</Label>
          <select className={FIELD} value={f.over_plan} onChange={e => set('over_plan', e.target.value)} data-testid="site-work-over-plan">
            {Object.entries(OVER_PLAN).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select></div>
        <div className="space-y-1"><Label>Note</Label><Input value={f.note} maxLength={500} onChange={e => set('note', e.target.value)} placeholder="Optional" data-testid="site-work-note" /></div>
        {work && <div className="space-y-1"><Label>Status</Label>
          <select className={FIELD} value={f.status} onChange={e => set('status', e.target.value)} data-testid="site-work-status">
            <option value="active">Active</option><option value="inactive">Band (no new use)</option>
          </select></div>}
        {work && <p className="text-xs text-slate-500">Old records keep the name they were saved with.</p>}
      </div>
      <div className="flex justify-end gap-3 pt-4">
        <Button variant="outline" onClick={onClose} data-testid="site-work-cancel">Cancel</Button>
        <Button onClick={save} disabled={saving} className="btn-glossy-primary" data-access-permission={work ? 'masters.site_work.edit' : 'masters.site_work.create'} data-testid="site-work-save">
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-2 h-4 w-4" />{work ? 'Update' : 'Create'}</>}
        </Button>
      </div>
    </ReportModal>
  );
};
