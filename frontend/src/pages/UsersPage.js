import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { userAPI, designationAPI, siteAPI } from '../services/api';
import api from '../services/managedAxios';
import { 
  Users, CheckCircle, XCircle, Clock, Edit, Shield, MapPin, KeyRound, Lock
} from 'lucide-react';
import { Button } from '../components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '../components/ui/dialog';
import { Checkbox } from '../components/ui/checkbox';
import { toast } from 'sonner';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { ResetPinDialog } from '../components/auth/ResetPinDialog';

const UsersPage = () => {
  const { hasPermission, user: me } = useAuth();
  const isOwner = Boolean(me?.is_owner);
  const [pins, setPins] = useState({});
  const [resetFor, setResetFor] = useState(null);
  const [users, setUsers] = useState([]);
  const [pendingUsers, setPendingUsers] = useState([]);
  const [designations, setDesignations] = useState([]);
  const [sites, setSites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [approveDialog, setApproveDialog] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [selectedDesignation, setSelectedDesignation] = useState('');
  const [selectedSites, setSelectedSites] = useState([]);
  const [roles, setRoles] = useState([]);
  const [selectedRoles, setSelectedRoles] = useState([]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [usersRes, pendingRes, desigRes, sitesRes, rolesRes, pinsRes] = await Promise.all([
        userAPI.getUsers(),
        hasPermission('user_approve') ? userAPI.getPendingUsers() : Promise.resolve({ data: { users: [] } }),
        designationAPI.getDesignations(),
        siteAPI.getSites(),
        api.get('/api/access-control/roles').catch(() => ({ data: { roles: [] } })),
        isOwner ? api.get('/api/auth/pins').catch(() => ({ data: { people: [] } })) : Promise.resolve({ data: { people: [] } })
      ]);
      setPins(Object.fromEntries((pinsRes.data.people || []).map(p => [p.user_id, p])));
      setUsers(usersRes.data.users || []);
      setPendingUsers(pendingRes.data.users || []);
      setDesignations(desigRes.data.designations || []);
      setSites(sitesRes.data.sites || []);
      setRoles((rolesRes.data.roles || []).filter(r => !r.protected && r.active !== false));
    } catch (error) {
      console.error('Failed to load data:', error);
      toast.error('Failed to load users');
    } finally {
      setLoading(false);
    }
  }, [hasPermission, isOwner]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openApproveDialog = (user) => {
    setSelectedUser(user);
    setSelectedDesignation('');
    setSelectedSites([]);
    setSelectedRoles([]);
    setApproveDialog(true);
  };

  const handleApprove = async () => {
    if (!selectedDesignation) {
      toast.error('Please select a designation');
      return;
    }

    try {
      await userAPI.approveUser({
        user_id: selectedUser.id,
        designation_id: selectedDesignation,
        assigned_site_ids: selectedSites,
        role_ids: selectedRoles
      });
      toast.success('User approved successfully!');
      setApproveDialog(false);
      loadData();
    } catch (error) {
      const message = error.response?.data?.detail || 'Failed to approve user';
      toast.error(message);
    }
  };

  const handleReject = async (userId) => {
    try {
      await userAPI.rejectUser(userId);
      toast.success('User rejected');
      loadData();
    } catch (error) {
      toast.error('Failed to reject user');
    }
  };

  const toggleSite = (siteId) => {
    setSelectedSites(prev => 
      prev.includes(siteId) 
        ? prev.filter(id => id !== siteId)
        : [...prev, siteId]
    );
  };

  const toggleRole = (roleId) => {
    setSelectedRoles(prev => (prev.includes(roleId) ? prev.filter(id => id !== roleId) : [...prev, roleId]));
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'approved':
        return <span className="checked-badge flex items-center gap-1"><CheckCircle className="w-3 h-3" /> Approved</span>;
      case 'pending':
        return <span className="status-pending flex items-center gap-1"><Clock className="w-3 h-3" /> Pending</span>;
      case 'rejected':
        return <span className="status-rejected flex items-center gap-1"><XCircle className="w-3 h-3" /> Rejected</span>;
      default:
        return <span className="bg-slate-100 text-slate-700 px-2 py-1 rounded-full text-xs">{status}</span>;
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="users-page">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-800">User Management</h1>
        <p className="text-slate-500 mt-1">Manage users and approve registrations</p>
      </div>

      {/* Pending Approvals */}
      {pendingUsers.length > 0 && hasPermission('user_approve') && (
        <div className="glass-card p-6 border-l-4 border-yellow-500 bg-yellow-50/30">
          <div className="flex items-center gap-2 mb-4">
            <Clock className="w-5 h-5 text-yellow-600" />
            <h2 className="text-lg font-semibold text-slate-800">
              Pending Approvals ({pendingUsers.length})
            </h2>
          </div>
          <div className="space-y-3">
            {pendingUsers.map(user => (
              <div 
                key={user.id}
                className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-4 bg-white rounded-xl"
                data-testid={`pending-user-${user.id}`}
              >
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-gradient-to-br from-yellow-400 to-yellow-500 flex items-center justify-center text-white font-bold">
                    {user.name?.charAt(0) || '?'}
                  </div>
                  <div>
                    <p className="font-medium text-slate-800">{user.name}</p>
                    <p className="text-sm text-slate-500">{user.phone}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2 ml-13 md:ml-0">
                  <Button
                    variant="outline"
                    className="text-red-600 border-red-200 hover:bg-red-50"
                    onClick={() => handleReject(user.id)}
                    data-testid={`reject-user-${user.id}`}
                  >
                    <XCircle className="w-4 h-4 mr-2" />
                    Reject
                  </Button>
                  <Button
                    className="bg-emerald-500 hover:bg-emerald-600 text-white"
                    onClick={() => openApproveDialog(user)}
                    data-testid={`approve-user-${user.id}`}
                  >
                    <CheckCircle className="w-4 h-4 mr-2" />
                    Approve
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* All Users */}
      <div className="glass-card overflow-hidden">
        <div className="p-4 border-b border-slate-100">
          <h2 className="text-lg font-semibold text-slate-800">All Users</h2>
        </div>
        
        {users.length === 0 ? (
          <div className="text-center py-16">
            <Users className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <p className="text-slate-500">No users found</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full table-glossy">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Phone</th>
                  <th>Designation</th>
                  <th>Status</th>
                  <th>Assigned Sites</th>
                  {isOwner && <th>Sign-in PIN</th>}
                </tr>
              </thead>
              <tbody>
                {users.map(user => (
                  <tr key={user.id} data-testid={`user-row-${user.id}`}>
                    <td>
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-sky-400 to-pink-500 flex items-center justify-center text-white text-sm font-bold">
                          {user.name?.charAt(0) || '?'}
                        </div>
                        <div>
                          <p className="font-medium text-slate-800">{user.name}</p>
                          {user.is_owner && (
                            <span className="text-xs text-pink-600 font-medium">Owner</span>
                          )}
                        </div>
                      </div>
                    </td>
                    <td>{user.phone}</td>
                    <td>
                      <span className="flex items-center gap-1">
                        <Shield className="w-3 h-3 text-sky-500" />
                        {user.designation_name || (user.is_owner ? 'Owner' : '-')}
                      </span>
                    </td>
                    <td>{getStatusBadge(user.status)}</td>
                    <td>
                      {user.assigned_site_ids?.length > 0 ? (
                        <span className="flex items-center gap-1 text-sm text-slate-600">
                          <MapPin className="w-3 h-3" />
                          {user.assigned_site_ids.length} sites
                        </span>
                      ) : (
                        <span className="text-sm text-slate-400">All sites</span>
                      )}
                    </td>
                    {isOwner && (
                      <td data-testid={`user-pin-cell-${user.id}`}>
                        <div className="flex flex-wrap items-center gap-2">
                          {pins[user.id]?.locked ? (
                            <span className="inline-flex items-center gap-1 rounded-full bg-red-100 px-2 py-0.5 text-xs font-semibold text-red-700" data-testid={`user-pin-status-${user.id}`}><Lock className="h-3 w-3" />Locked</span>
                          ) : pins[user.id]?.has_pin ? (
                            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-700" data-testid={`user-pin-status-${user.id}`}><KeyRound className="h-3 w-3" />PIN set</span>
                          ) : (
                            <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-800" data-testid={`user-pin-status-${user.id}`}>No PIN yet</span>
                          )}
                          {user.is_owner ? (
                            <span className="text-xs text-slate-400" data-testid={`user-pin-owner-note-${user.id}`}>Reset only by SitePe support</span>
                          ) : (pins[user.id]?.has_pin || pins[user.id]?.locked) && (
                            <Button size="sm" variant="outline" className="h-7 border-rose-200 px-2 text-xs text-rose-700 hover:bg-rose-50" onClick={() => setResetFor(user)} data-testid={`reset-pin-btn-${user.id}`}>Reset PIN</Button>
                          )}
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Approve Dialog */}
      <Dialog open={approveDialog} onOpenChange={setApproveDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Approve User</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div className="p-4 bg-slate-50 rounded-xl">
              <p className="font-semibold text-slate-800">{selectedUser?.name}</p>
              <p className="text-sm text-slate-500">{selectedUser?.phone}</p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium text-slate-700">Designation *</label>
              <Select value={selectedDesignation} onValueChange={setSelectedDesignation}>
                <SelectTrigger data-testid="select-designation">
                  <SelectValue placeholder="Select designation" />
                </SelectTrigger>
                <SelectContent>
                  {designations.filter(d => !d.is_admin && (d.name || '').toLowerCase() !== 'super admin').map(d => (
                    <SelectItem key={d.id} value={d.id}>{d.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-slate-500" data-testid="approve-super-admin-hint">Super Admin banana hai? Pehle yahan approve kijiye, phir Access Control mein Super Admin role dijiye.</p>
            </div>

            <div className="space-y-2" data-testid="approve-roles">
              <label className="text-sm font-medium text-slate-700">Access role</label>
              <p className="text-xs text-slate-500 mb-2">Role = sections par ticks ka naam diya hua set. Baad mein Access Control se badal sakte hain.</p>
              {roles.length === 0 ? (
                <p className="rounded-xl bg-amber-50 p-3 text-xs text-amber-900" data-testid="approve-roles-empty">Abhi koi role nahi bana. Approve ke baad Access Control mein is employee ko sections par tick dijiye, warna use koi screen nahi dikhegi.</p>
              ) : (
                <div className="max-h-40 overflow-y-auto space-y-2 p-2 bg-slate-50 rounded-xl">
                  {roles.map(role => (
                    <label key={role.id} className="flex items-center gap-3 p-2 hover:bg-white rounded-lg cursor-pointer">
                      <Checkbox checked={selectedRoles.includes(role.id)} onCheckedChange={() => toggleRole(role.id)} data-testid={`approve-role-${role.id}`} />
                      <span className="text-sm text-slate-700">{role.name}</span>
                    </label>
                  ))}
                </div>
              )}
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium text-slate-700">Assign Sites (Optional)</label>
              <p className="text-xs text-slate-500 mb-2">Leave empty for access to all sites</p>
              <div className="max-h-48 overflow-y-auto space-y-2 p-2 bg-slate-50 rounded-xl">
                {sites.map(site => (
                  <label 
                    key={site.id}
                    className="flex items-center gap-3 p-2 hover:bg-white rounded-lg cursor-pointer"
                  >
                    <Checkbox
                      checked={selectedSites.includes(site.id)}
                      onCheckedChange={() => toggleSite(site.id)}
                    />
                    <span className="text-sm text-slate-700">{site.name}</span>
                    {site.is_office && (
                      <span className="text-xs bg-pink-100 text-pink-700 px-2 py-0.5 rounded">Office</span>
                    )}
                  </label>
                ))}
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setApproveDialog(false)}>
              Cancel
            </Button>
            <Button 
              className="bg-emerald-500 hover:bg-emerald-600 text-white"
              onClick={handleApprove}
              data-testid="confirm-approve-btn"
            >
              Approve User
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <ResetPinDialog person={resetFor} onClose={() => setResetFor(null)} onDone={() => { setResetFor(null); loadData(); }} />
    </div>
  );
};

export default UsersPage;
