import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { designationAPI } from '../services/api';
import { 
  Plus, Edit, Shield, Save, Loader2, Check
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Switch } from '../components/ui/switch';
import { Checkbox } from '../components/ui/checkbox';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '../components/ui/dialog';
import { toast } from 'sonner';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const DesignationsPage = () => {
  const { hasPermission } = useAuth();
  const [designations, setDesignations] = useState([]);
  const [permissions, setPermissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editDesig, setEditDesig] = useState(null);
  const [form, setForm] = useState({ name: '', description: '', is_admin: false, permissions: [] });

  useEffect(() => { loadData(); }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [desigRes, permRes] = await Promise.all([
        designationAPI.getDesignations(),
        designationAPI.getPermissions()
      ]);
      setDesignations(desigRes.data.designations || []);
      setPermissions(permRes.data.permissions || []);
    } catch { toast.error('Failed to load data'); }
    finally { setLoading(false); }
  };

  const openCreate = () => {
    setEditDesig(null);
    setForm({ name: '', description: '', is_admin: false, permissions: [] });
    setDialogOpen(true);
  };

  const openEdit = (desig) => {
    setEditDesig(desig);
    setForm({ name: desig.name, description: desig.description || '', is_admin: desig.is_admin, permissions: desig.permissions || [] });
    setDialogOpen(true);
  };

  const togglePermission = (code) => {
    setForm(prev => ({
      ...prev,
      permissions: prev.permissions.includes(code) ? prev.permissions.filter(p => p !== code) : [...prev.permissions, code]
    }));
  };

  const handleSave = async () => {
    if (!form.name) { toast.error('Name is required'); return; }
    setSaving(true);
    try {
      if (editDesig) { await designationAPI.updateDesignation(editDesig.id, form); toast.success('Designation updated'); }
      else { await designationAPI.createDesignation(form); toast.success('Designation created'); }
      setDialogOpen(false);
      loadData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  // Group permissions by module
  const groupedPerms = {};
  permissions.forEach(p => {
    const mod = p.module || 'general';
    if (!groupedPerms[mod]) groupedPerms[mod] = [];
    groupedPerms[mod].push(p);
  });

  return (
    <div className="space-y-6 animate-slide-in" data-testid="designations-page">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="designations-title">Designations</h1>
          <p className="text-slate-500 mt-1">Manage roles and permissions</p>
        </div>
        {hasPermission('designation_manage') && (
          <Button onClick={openCreate} className="btn-glossy-primary" data-testid="new-desig-btn">
            <Plus className="w-5 h-5 mr-2" />New Designation
          </Button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {loading ? (
          <div className="col-span-3 flex items-center justify-center h-48"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>
        ) : designations.length === 0 ? (
          <div className="col-span-3 glass-card p-16 text-center"><Shield className="w-16 h-16 mx-auto text-slate-300 mb-4" /><p className="text-slate-500">No designations found</p></div>
        ) : (
          designations.map(desig => (
            <div key={desig.id} className="glass-card p-6 hover:shadow-xl transition-all" data-testid={`desig-card-${desig.id}`}>
              <div className="flex items-start justify-between mb-3">
                <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${desig.is_admin ? 'bg-gradient-to-br from-yellow-400 to-orange-500' : 'bg-gradient-to-br from-sky-400 to-sky-600'}`}>
                  <Shield className="w-5 h-5 text-white" />
                </div>
                {hasPermission('designation_manage') && (
                  <Button size="sm" variant="ghost" onClick={() => openEdit(desig)} data-testid={`edit-desig-${desig.id}`}><Edit className="w-4 h-4" /></Button>
                )}
              </div>
              <h3 className="text-lg font-bold text-slate-800">{desig.name}</h3>
              {desig.description && <p className="text-sm text-slate-500 mt-1">{desig.description}</p>}
              {desig.is_admin && <span className="inline-block mt-2 px-2 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-700">Admin Access</span>}
              <div className="mt-3 pt-3 border-t border-slate-100">
                <p className="text-xs text-slate-500">{desig.is_admin ? 'All permissions' : `${(desig.permissions || []).length} permissions`}</p>
              </div>
            </div>
          ))
        )}
      </div>

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-2xl max-h-[80vh] overflow-y-auto">
          <DialogHeader><DialogTitle>{editDesig ? 'Edit Designation' : 'New Designation'}</DialogTitle></DialogHeader>
          <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }}>
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 space-y-2"><Label>Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="e.g., Site Supervisor" data-testid="desig-name" /></div>
              <div className="col-span-2 space-y-2"><Label>Description</Label><Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Brief description" /></div>
            </div>

            <div className="flex items-center justify-between p-4 bg-yellow-50 rounded-xl border border-yellow-200">
              <div>
                <p className="font-medium text-slate-800">Admin Access</p>
                <p className="text-sm text-slate-500">Grants all permissions automatically</p>
              </div>
              <Switch checked={form.is_admin} onCheckedChange={(v) => setForm({ ...form, is_admin: v })} data-testid="desig-admin-switch" />
            </div>

            {!form.is_admin && (
              <div className="space-y-4">
                <Label className="text-base">Permissions</Label>
                {Object.entries(groupedPerms).map(([module, perms]) => (
                  <div key={module} className="p-4 bg-slate-50 rounded-xl">
                    <h4 className="text-sm font-semibold text-slate-700 uppercase tracking-wider mb-3 capitalize">{module}</h4>
                    <div className="grid grid-cols-2 gap-2">
                      {perms.map(perm => (
                        <label key={perm.code} className="flex items-center gap-2 text-sm cursor-pointer p-1 rounded hover:bg-white">
                          <Checkbox
                            checked={form.permissions.includes(perm.code)}
                            onCheckedChange={() => togglePermission(perm.code)}
                          />
                          <span className="text-slate-700">{perm.name}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary" data-testid="save-desig-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editDesig ? 'Update' : 'Create'}</>}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default DesignationsPage;
