import React, { useEffect, useMemo, useState } from 'react';
import api from '../../services/managedAxios';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { Input } from '../ui/input';
import { Button } from '../ui/button';
import { PermissionTree } from './PermissionTree';
import { SectionGrid } from './SectionGrid';
import { withCaPayment } from './caPaymentTick';

const NONE = new Set();

// A role is a named set of section ticks: tick a section, open it and remove the parts this role must not have.
export const RoleEditor = ({ role, catalogue, onClose, onSaved }) => {
  const [name, setName] = useState(role?.name || ''); const [keys, setKeys] = useState(role?.permission_keys || []);
  const [layout, setLayout] = useState([]);
  const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  useEffect(() => { api.get('/api/access-control/sections').then(r => setLayout(r.data.sections)).catch(() => setError('Section list load nahi hui')); }, []);
  const have = useMemo(() => new Set(keys), [keys]);
  const change = next => setKeys(withCaPayment(keys, next));
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try { const data = { name, permission_keys: keys, expected_revision: role?.revision }; if (role?.id) await api.put(`/api/access-control/roles/${role.id}`, data); else await api.post('/api/access-control/roles', data); await onSaved(); onClose(); }
    catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Role could not be saved'); } finally { setBusy(false); }
  };
  return (
    <Dialog open onOpenChange={open => !open && !busy && onClose()}>
      <DialogContent data-testid="role-editor-dialog" className="max-h-[90dvh] max-w-4xl overflow-y-auto">
        <DialogHeader><DialogTitle>{role ? 'Edit role' : 'Create role'}</DialogTitle></DialogHeader>
        <form onSubmit={submit} className="space-y-4">
          <label className="block text-sm">Role name<Input data-testid="role-name" required minLength={2} maxLength={80} value={name} onChange={e => setName(e.target.value)} /></label>
          <div className="space-y-2">
            <p className="text-sm font-semibold text-slate-900">Section access <span className="font-normal text-slate-500">· {keys.length} permissions chuni hain</span></p>
            <SectionGrid layout={layout} have={have} locked={NONE} selected={keys} onChange={change} disabled={busy} prefix="role-section" />
            <p className="text-xs text-slate-500">Section par tick = uske saare hisse. Section kholkar jo hissa is role ko nahi dena, uska tick hata dijiye.</p>
          </div>
          <details className="border-y py-3"><summary className="cursor-pointer text-sm font-semibold" data-testid="role-advanced">Advanced: poora permission ped</summary><div className="mt-3"><PermissionTree catalogue={catalogue} selected={keys} onChange={change} prefix="role-permissions" /></div></details>
          {error && <p role="alert" className="text-sm text-red-700" data-testid="role-save-error">{error}</p>}
          <div className="sticky bottom-0 flex justify-end gap-2 bg-white py-2"><Button type="button" variant="outline" onClick={onClose} data-testid="role-cancel">Cancel</Button><Button disabled={busy} type="submit" data-testid="role-save">{busy ? 'Saving…' : 'Save role'}</Button></div>
        </form>
      </DialogContent>
    </Dialog>
  );
};
