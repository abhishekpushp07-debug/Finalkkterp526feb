import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ShieldCheck, Plus, Pencil, Trash2, Save } from 'lucide-react';
import api from '../services/managedAxios';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Checkbox } from '../components/ui/checkbox';
import { PermissionTree } from '../components/access/PermissionTree';
import { RoleEditor } from '../components/access/RoleEditor';
import { SectionAccess, AccessMatrix } from '../components/access/SectionAccess';
import { GlobalHistoryButton } from '../components/access/GlobalHistory';
import { withCaPayment } from '../components/access/caPaymentTick';

export default function AccessControlPage() {
  const { user, refreshAccess } = useAuth();
  const [users, setUsers] = useState([]); const [search, setSearch] = useState(''); const [cursor, setCursor] = useState(null);
  const [catalogue, setCatalogue] = useState([]); const [roles, setRoles] = useState([]); const [target, setTarget] = useState(null);
  const [roleIds, setRoleIds] = useState([]); const [direct, setDirect] = useState([]); const [editing, setEditing] = useState(undefined);
  const [message, setMessage] = useState(''); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const [confirmSuper, setConfirmSuper] = useState(false);
  const seq = useRef(0);
  const loadRoles = useCallback(async () => setRoles((await api.get('/api/access-control/roles')).data.roles), []);
  useEffect(() => { Promise.all([api.get('/api/access-control/catalog'), loadRoles()]).then(([c]) => setCatalogue(c.data.permissions)).catch(() => setError('Access catalogue could not be loaded')); }, [loadRoles]);
  const loadUsers = async (after = null) => { try { const r = await api.get('/api/access-control/users', { params: { search, after } }); setUsers(p => after ? [...p, ...r.data.users] : r.data.users); setCursor(r.data.next_cursor); } catch (e) { setError('Users could not be loaded'); } };
  useEffect(() => { const timer = setTimeout(() => loadUsers(), 250); return () => clearTimeout(timer); }, [search]); // eslint-disable-line react-hooks/exhaustive-deps
  const selectUser = async id => {
    const current = ++seq.current; setError(''); setMessage(''); setBusy(true); setConfirmSuper(false);
    try { const r = (await api.get(`/api/access-control/users/${id}`)).data; if (current === seq.current) { setTarget(r); setRoleIds(r.role_ids || []); setDirect(r.legacy_access && !r.is_super_admin ? r.permission_keys : r.direct_permission_keys || []); } }
    catch (e) { setError('User access could not be loaded'); } finally { if (current === seq.current) setBusy(false); }
  };
  const inherited = roles.filter(r => roleIds.includes(r.id)).flatMap(r => r.permission_keys);
  const changeDirect = next => setDirect(withCaPayment(direct, next, inherited));
  const save = async () => {
    setBusy(true); setError(''); setMessage('');
    try { await api.put(`/api/access-control/users/${target.user.id}`, { role_ids: roleIds, direct_permission_keys: direct, expected_revision: target.access_revision, confirm_super_admin: confirmSuper }); setMessage('Access saved. Effective on the next request.'); await selectUser(target.user.id); await refreshAccess(); setMessage('Access saved. Effective on the next request.'); }
    catch (e) { setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Access could not be saved'); } finally { setBusy(false); }
  };
  const removeRole = async role => { if (!window.confirm(`Delete unused role “${role.name}”?`)) return; try { await api.delete(`/api/access-control/roles/${role.id}`); await loadRoles(); } catch (e) { setError(e.response?.data?.detail || 'Role could not be deleted'); } };
  if (!user?.is_super_admin && !user?.is_owner) return <p role="alert" data-testid="access-control-denied">Super Admin access required.</p>;
  return <div className="space-y-6 min-w-0" data-testid="access-control-page">
    <header className="flex flex-wrap gap-3 justify-between items-center"><div><h1 className="text-2xl font-bold flex items-center gap-2"><ShieldCheck size={24} />Access control</h1><p className="text-sm text-slate-500" data-testid="access-catalogue-count">{catalogue.length} registered permissions</p></div><Button data-testid="access-create-role" onClick={() => setEditing(null)}><Plus size={15} className="mr-1" />Create role</Button></header>
    {error && <p role="alert" className="text-sm text-red-700 break-words" data-testid="access-error">{error}</p>}{message && <p role="status" className="text-sm text-teal-700" data-testid="access-saved">{message}</p>}
    <div className="grid lg:grid-cols-[260px_minmax(0,1fr)] gap-6">
      <aside className="space-y-3 min-w-0"><Input placeholder="Search employees" aria-label="Search employees" data-testid="access-user-search" value={search} onChange={e => setSearch(e.target.value)} /><div className="max-h-64 lg:max-h-[65vh] overflow-y-auto divide-y border-y">{users.map(u => <button key={u.id} className={`w-full text-left p-3 transition-colors ${target?.user.id === u.id ? 'bg-teal-50 text-teal-800' : 'hover:bg-slate-50'}`} onClick={() => selectUser(u.id)} data-testid={`access-user-${u.id}`}><p className="text-sm font-semibold break-words">{u.name}</p><p className="text-xs text-slate-500">{u.status}{u.is_owner ? ' · Owner' : ''}</p></button>)}</div>{cursor && <Button variant="outline" size="sm" onClick={() => loadUsers(cursor)} data-testid="access-users-more">More employees</Button>}</aside>
      <section className="min-w-0 space-y-5">
        {!target ? <p className="text-sm text-slate-500" data-testid="access-select-user">Select an employee</p> : <>
          <div className="flex gap-3 justify-between flex-wrap"><div><h2 className="text-lg font-semibold" data-testid="access-selected-name">{target.user.name}</h2><p className="text-xs text-slate-500" data-testid="access-user-basis">{target.is_super_admin ? 'Super Admin · unrestricted' : target.legacy_access ? 'Existing grants preserved until saved' : 'Roles + direct grants'}</p></div><GlobalHistoryButton module="users" recordId={target.user.id} /></div>
          <details className="border-y py-3" open><summary className="text-sm font-semibold cursor-pointer" data-testid="access-roles-dropdown">Assigned roles · {roleIds.length}</summary><div className="mt-3 space-y-2">{roles.map(r => <div key={r.id} className="flex gap-2 items-center justify-between"><label className="text-sm flex gap-2 items-center min-w-0"><Checkbox disabled={target.is_super_admin || busy} data-testid={`access-role-${r.id}`} checked={roleIds.includes(r.id)} onCheckedChange={v => setRoleIds(p => v ? [...p, r.id] : p.filter(id => id !== r.id))} /><span className="break-words">{r.name}{r.protected ? ' · protected' : ''}</span></label>{!r.protected && <div className="flex"><Button aria-label={`Edit ${r.name}`} title="Edit role" size="icon" variant="ghost" data-testid={`access-edit-role-${r.id}`} onClick={() => setEditing(r)}><Pencil size={14} /></Button><Button aria-label={`Delete ${r.name}`} title="Delete role" size="icon" variant="ghost" data-testid={`access-delete-role-${r.id}`} onClick={() => removeRole(r)}><Trash2 size={14} /></Button></div>}</div>)}</div></details>
          {roles.some(r => r.protected && roleIds.includes(r.id)) && !target.is_super_admin && <label className="flex gap-2 items-center text-amber-700 text-sm" data-testid="access-super-warning"><Checkbox data-testid="access-confirm-super" checked={confirmSuper} onCheckedChange={setConfirmSuper} />I confirm this protected Super Admin grant cannot later be restricted.</label>}
          {!target.is_super_admin && <SectionAccess target={target} direct={direct} inherited={inherited} onChange={changeDirect} disabled={busy} onSitesSaved={() => selectUser(target.user.id)} />}
          <details className="border-y py-3"><summary className="text-sm font-semibold cursor-pointer" data-testid="access-advanced">Advanced: poora permission ped</summary><div className="mt-3"><PermissionTree catalogue={catalogue} selected={target.is_super_admin ? catalogue.map(p => p.key) : direct} inherited={inherited} onChange={changeDirect} disabled={target.is_super_admin || busy} prefix="user-permissions" /></div></details>
          {!target.is_super_admin && <Button disabled={busy} data-testid="access-save" onClick={save}><Save size={15} className="mr-1" />{busy ? 'Saving…' : 'Save access'}</Button>}
        </>}
      </section>
    </div>
    <details className="rounded-xl border border-slate-200 p-4"><summary className="cursor-pointer text-base font-bold" data-testid="access-matrix-open">Kiske paas kya hai</summary><div className="mt-4"><AccessMatrix /></div></details>
    {editing !== undefined && <RoleEditor role={editing} catalogue={catalogue} onClose={() => setEditing(undefined)} onSaved={loadRoles} />}
  </div>;
}