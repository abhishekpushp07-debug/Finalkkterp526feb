import React, { useState, useEffect } from 'react';
import { partyAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { 
  Plus, Users, Building2, Truck, UserCog, Landmark, Edit, Search, MapPin
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { toast } from 'sonner';

const PartiesPage = () => {
  const { hasPermission } = useAuth();
  const { sites } = useSite();
  const [parties, setParties] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('supplier');
  const [search, setSearch] = useState('');
  const [showDialog, setShowDialog] = useState(false);
  const [editParty, setEditParty] = useState(null);
  const [formData, setFormData] = useState({
    party_type: 'supplier',
    name: '',
    code: '',
    phone: '',
    email: '',
    address: '',
    gstin: '',
    pan: '',
    bank_name: '',
    bank_account_no: '',
    bank_ifsc: '',
    opening_balance: 0,
    opening_balance_type: 'cr',
    assigned_site_id: null,
  });

  useEffect(() => {
    loadParties();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeTab]);

  const loadParties = async () => {
    setLoading(true);
    try {
      const response = await partyAPI.getParties(activeTab);
      setParties(response.data.parties || []);
    } catch (error) {
      console.error('Failed to load parties:', error);
      toast.error('Failed to load parties');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editParty) {
        await partyAPI.updateParty(editParty.id, { ...formData, party_type: activeTab });
        toast.success('Party updated successfully!');
      } else {
        await partyAPI.createParty({ ...formData, party_type: activeTab });
        toast.success('Party created successfully!');
      }
      setShowDialog(false);
      resetForm();
      loadParties();
    } catch (error) {
      const message = error.response?.data?.detail || 'Failed to save party';
      toast.error(message);
    }
  };

  const openEditDialog = (party) => {
    setEditParty(party);
    setFormData({
      party_type: party.party_type,
      name: party.name || '',
      code: party.code || '',
      phone: party.phone || '',
      email: party.email || '',
      address: party.address || '',
      gstin: party.gstin || '',
      pan: party.pan || '',
      bank_name: party.bank_name || '',
      bank_account_no: party.bank_account_no || '',
      bank_ifsc: party.bank_ifsc || '',
      opening_balance: party.opening_balance || 0,
      opening_balance_type: party.opening_balance_type || 'cr',
      assigned_site_id: party.assigned_site_id || null,
    });
    setShowDialog(true);
  };

  const openNewDialog = () => {
    resetForm();
    setShowDialog(true);
  };

  const resetForm = () => {
    setEditParty(null);
    setFormData({
      party_type: activeTab,
      name: '',
      code: '',
      phone: '',
      email: '',
      address: '',
      gstin: '',
      pan: '',
      bank_name: '',
      bank_account_no: '',
      bank_ifsc: '',
      opening_balance: 0,
      opening_balance_type: 'cr',
      assigned_site_id: null,
    });
  };

  const getPartyIcon = (type) => {
    switch (type) {
      case 'supplier': return Truck;
      case 'subcontractor': return Building2;
      case 'labour_contractor': return UserCog;
      case 'staff': return Users;
      case 'lender': return Landmark;
      default: return Users;
    }
  };

  const filteredParties = parties.filter(p => 
    p.name.toLowerCase().includes(search.toLowerCase())
  );

  const partyTypes = [
    { value: 'supplier', label: 'Suppliers', icon: Truck },
    { value: 'subcontractor', label: 'Subcontractors', icon: Building2 },
    { value: 'labour_contractor', label: 'Labour', icon: UserCog },
    { value: 'staff', label: 'Staff', icon: Users },
    { value: 'lender', label: 'Lenders', icon: Landmark },
  ];

  return (
    <div className="space-y-6 animate-slide-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Parties</h1>
          <p className="text-slate-500 mt-1">Manage suppliers, contractors, staff, and lenders</p>
        </div>
        {hasPermission('master_party') && (
          <Button onClick={openNewDialog} className="btn-glossy-primary" data-testid="new-party-btn">
            <Plus className="w-5 h-5 mr-2" />
            New Party
          </Button>
        )}
      </div>

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <div className="glass-card p-2">
          <TabsList className="w-full grid grid-cols-5 bg-slate-100/50 rounded-xl p-1">
            {partyTypes.map(type => (
              <TabsTrigger 
                key={type.value}
                value={type.value}
                className="rounded-lg data-[state=active]:bg-white data-[state=active]:shadow-sm"
                data-testid={`tab-${type.value}`}
              >
                <type.icon className="w-4 h-4 mr-2" />
                <span className="hidden md:inline">{type.label}</span>
              </TabsTrigger>
            ))}
          </TabsList>
        </div>

        <div className="glass-card p-4">
          <div className="relative mb-4">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <Input
              placeholder="Search parties..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-12"
              data-testid="search-parties"
            />
          </div>

          {loading ? (
            <div className="flex items-center justify-center h-32">
              <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
            </div>
          ) : filteredParties.length === 0 ? (
            <div className="text-center py-12">
              <Users className="w-12 h-12 mx-auto text-slate-300 mb-3" />
              <p className="text-slate-500">No parties found</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filteredParties.map(party => {
                const Icon = getPartyIcon(party.party_type);
                return (
                  <div 
                    key={party.id}
                    className="p-4 bg-slate-50 rounded-xl hover:shadow-md transition-all"
                    data-testid={`party-${party.id}`}
                  >
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-sky-400 to-sky-600 flex items-center justify-center">
                          <Icon className="w-5 h-5 text-white" />
                        </div>
                        <div>
                          <h3 className="font-semibold text-slate-800">{party.name}</h3>
                          {party.code && <p className="text-xs text-slate-500">{party.code}</p>}
                        </div>
                      </div>
                      {hasPermission('master_party') && (
                        <Button 
                          size="sm" 
                          variant="ghost"
                          onClick={() => openEditDialog(party)}
                          data-testid={`edit-party-${party.id}`}
                        >
                          <Edit className="w-4 h-4" />
                        </Button>
                      )}
                    </div>
                    <div className="space-y-1 text-sm text-slate-600">
                      {party.phone && <p>{party.phone}</p>}
                      {party.gstin && <p>GSTIN: {party.gstin}</p>}
                      {party.party_type === 'staff' && (
                        <p className="flex items-center gap-1 text-xs text-indigo-600">
                          <MapPin className="w-3 h-3" />
                          {party.assigned_site_id ? (sites || []).find(s => s.id === party.assigned_site_id)?.name || 'Assigned Site' : 'Office (Default)'}
                        </p>
                      )}
                      {party.opening_balance > 0 && (
                        <p className="font-medium">
                          Opening: ₹{party.opening_balance.toLocaleString('en-IN')} {party.opening_balance_type.toUpperCase()}
                        </p>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </Tabs>

      {/* Party Dialog */}
      <Dialog open={showDialog} onOpenChange={setShowDialog}>
        <DialogContent className="sm:max-w-lg max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{editParty ? 'Edit Party' : 'New Party'}</DialogTitle>
          </DialogHeader>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 space-y-2">
                <Label>Name *</Label>
                <Input
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  required
                  data-testid="party-name"
                />
              </div>
              <div className="space-y-2">
                <Label>Code</Label>
                <Input
                  value={formData.code}
                  onChange={(e) => setFormData({ ...formData, code: e.target.value })}
                  data-testid="party-code"
                />
              </div>
              <div className="space-y-2">
                <Label>Phone</Label>
                <Input
                  value={formData.phone}
                  onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                  data-testid="party-phone"
                />
              </div>
              <div className="col-span-2 space-y-2">
                <Label>Address</Label>
                <Input
                  value={formData.address}
                  onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label>GSTIN</Label>
                <Input
                  value={formData.gstin}
                  onChange={(e) => setFormData({ ...formData, gstin: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label>PAN</Label>
                <Input
                  value={formData.pan}
                  onChange={(e) => setFormData({ ...formData, pan: e.target.value })}
                />
              </div>
              <div className="col-span-2 border-t pt-4">
                <p className="text-sm font-medium text-slate-700 mb-3">Bank Details</p>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Bank Name</Label>
                    <Input
                      value={formData.bank_name}
                      onChange={(e) => setFormData({ ...formData, bank_name: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Account No</Label>
                    <Input
                      value={formData.bank_account_no}
                      onChange={(e) => setFormData({ ...formData, bank_account_no: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>IFSC</Label>
                    <Input
                      value={formData.bank_ifsc}
                      onChange={(e) => setFormData({ ...formData, bank_ifsc: e.target.value })}
                    />
                  </div>
                </div>
              </div>
              <div className="col-span-2 border-t pt-4">
                <p className="text-sm font-medium text-slate-700 mb-3">Opening Balance</p>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Amount</Label>
                    <Input
                      type="number"
                      value={formData.opening_balance}
                      onChange={(e) => setFormData({ ...formData, opening_balance: parseFloat(e.target.value) || 0 })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Type</Label>
                    <Select 
                      value={formData.opening_balance_type} 
                      onValueChange={(v) => setFormData({ ...formData, opening_balance_type: v })}
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="cr">Credit (We Owe)</SelectItem>
                        <SelectItem value="dr">Debit (They Owe)</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
              </div>
              {activeTab === 'staff' && (
                <div className="col-span-2 border-t pt-4">
                  <p className="text-sm font-medium text-slate-700 mb-3">Salary Site Assignment</p>
                  <div className="space-y-2">
                    <Label>Assigned Site (salary expense posts here)</Label>
                    <Select
                      value={formData.assigned_site_id || 'office_default'}
                      onValueChange={(v) => setFormData({ ...formData, assigned_site_id: v === 'office_default' ? null : v })}
                    >
                      <SelectTrigger data-testid="assigned-site-select">
                        <SelectValue placeholder="Office (Default)" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="office_default">Office (Default)</SelectItem>
                        {(sites || []).filter(s => !s.is_office).map(s => (
                          <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <p className="text-xs text-slate-400">If assigned to a site, salary expense counts toward that site's P&L.</p>
                  </div>
                </div>
              )}
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setShowDialog(false)}>
                Cancel
              </Button>
              <Button type="submit" className="btn-glossy-primary" data-testid="save-party-btn">
                {editParty ? 'Update' : 'Create'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default PartiesPage;
