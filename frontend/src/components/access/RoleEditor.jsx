import React, { useState } from 'react';
import api from '../../services/managedAxios';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { Input } from '../ui/input';
import { Button } from '../ui/button';
import { PermissionTree } from './PermissionTree';

export const RoleEditor = ({ role, catalogue, onClose, onSaved }) => {
  const [name, setName] = useState(role?.name || ''); const [keys, setKeys] = useState(role?.permission_keys || []);
  const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try { const data = { name, permission_keys: keys, expected_revision: role?.revision }; if (role?.id) await api.put(`/api/access-control/roles/${role.id}`, data); else await api.post('/api/access-control/roles', data); await onSaved(); onClose(); }
    catch (e) { setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Role could not be saved'); } finally { setBusy(false); }
  };
  return <Dialog open onOpenChange={open => !open && !busy && onClose()}><DialogContent data-testid="role-editor-dialog" className="max-w-4xl max-h-[90dvh] overflow-y-auto"><DialogHeader><DialogTitle>{role ? 'Edit role' : 'Create role'}</DialogTitle></DialogHeader><form onSubmit={submit} className="space-y-4"><label className="text-sm">Role name<Input data-testid="role-name" required minLength={2} maxLength={80} value={name} onChange={e => setName(e.target.value)} /></label><PermissionTree catalogue={catalogue} selected={keys} onChange={setKeys} prefix="role-permissions" />{error && <p role="alert" className="text-sm text-red-700" data-testid="role-save-error">{error}</p>}<div className="flex justify-end gap-2 sticky bottom-0 py-2 bg-white"><Button type="button" variant="outline" onClick={onClose} data-testid="role-cancel">Cancel</Button><Button disabled={busy} type="submit" data-testid="role-save">{busy ? 'Saving…' : 'Save role'}</Button></div></form></DialogContent></Dialog>;
};