import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { partyAPI, partyTypeAPI, formatCurrency } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { Plus, Users, Building2, Truck, UserCog, Landmark, Edit, Search, MapPin, Zap, HardHat, ArrowLeft } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { ReportModal } from '../components/ReportModal.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { HisaabPick, PartyTypeModelsButton } from '../components/masters/PartyTypeModels';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { toast } from 'sonner';
import PageSkeleton from '../components/PageSkeleton';
import { useItemCategories, CategoryChips, CategoryNames, identityAPI, pendingEntryReturn, partyKind } from '../components/masters/ItemIdentity';
import { MastersOrderBar } from '../components/masters/MastersOrderBar';
import { PartyBankEditor, partyBanksOf, partyBanksToSend, partyBankLabel } from '../components/parties/PartyBankAccounts';
import { cleanPan, panError } from '../components/parties/panRule';
import { NONE, clientName, saveClientTag, useClients, words } from '../components/clientPortal/clientApi';
import { ClientChip, ClientFilter, ClientPicker } from '../components/clientPortal/ClientPicker';

const ICON_MAP = { Truck, Building2, UserCog, Users, Landmark, Zap, HardHat };
const getIconComponent = (iconName) => ICON_MAP[iconName] || Users;

const formOf = (party) => ({
  party_type: party.party_type,
  name: party.name || '',
  code: party.code || '',
  phone: party.phone || '',
  email: party.email || '',
  address: party.address || '',
  gstin: party.gstin || '',
  pan: party.pan || '',
  bank_accounts: partyBanksOf(party),
  opening_balance: party.opening_balance || 0,
  opening_balance_type: party.opening_balance_type || 'cr',
  assigned_site_id: party.assigned_site_id || null,
  item_category_ids: party.item_category_ids || [],
});

const PartiesPage = () => {
  const { hasPermission, user } = useAuth();
  const { sites } = useSite();
  // Client Portal tag (owner plan 2026-12-03): Owner / Super Admin set it; the list shows the name and filters by it.
  const boss = Boolean(user?.is_owner || user?.is_super_admin);
  const { clients } = useClients();
  const [partyClient, setPartyClient] = useState(NONE);
  const [clientFilter, setClientFilter] = useState('all');
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const editId = params.get('edit');
  const [returnTo, setReturnTo] = useState(null);
  const [parties, setParties] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [initialLoad, setInitialLoad] = useState(true);
  const [activeTab, setActiveTab] = useState('');
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [nextCursor, setNextCursor] = useState(null);
  const [totalCount, setTotalCount] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [showDialog, setShowDialog] = useState(false);
  const [editParty, setEditParty] = useState(null);
  const [partyTypes, setPartyTypes] = useState([]);
  const { categories: itemCategories } = useItemCategories(true);
  const [showNewTypeDialog, setShowNewTypeDialog] = useState(false);
  const [newTypeForm, setNewTypeForm] = useState({ code: '', label: '', hisaab_model: '' });
  const PAGE_SIZE = 50;
  const scrollRef = useRef(null);
  const abortRef = useRef(null);
  const [formData, setFormData] = useState({
    party_type: 'supplier',
    name: '',
    code: '',
    phone: '',
    email: '',
    address: '',
    gstin: '',
    pan: '',
    bank_accounts: [],
    opening_balance: 0,
    opening_balance_type: 'cr',
    assigned_site_id: null,
    item_category_ids: [],
  });
  const [banksChanged, setBanksChanged] = useState(false);

  // Fetch dynamic party types
  useEffect(() => {
    partyTypeAPI.list().then(r => {
      const types = r.data?.party_types || [];
      setPartyTypes(types);
      if (types.length > 0 && !activeTab) setActiveTab(types[0].code);
    }).catch(() => toast.error('Failed to load party types'));
  }, []);

  // ?edit=<party id> ("Category jodo" on an entry form) opens that party's form here.
  useEffect(() => {
    if (!editId || !partyTypes.length) return;
    setParams({}, { replace: true });
    if (!hasPermission('master_party')) return;
    identityAPI.party(editId).then(res => {
      const party = res.data.party;
      setActiveTab(party.party_type);
      setEditParty(party);
      setPartyClient(party.client_company_id || NONE);
      setFormData(formOf(party));
      setBanksChanged(false);
      setShowDialog(true);
      setReturnTo(pendingEntryReturn(party.id));
    }).catch(() => toast.error('Party nahi mili'));
  }, [editId, partyTypes.length]); // eslint-disable-line react-hooks/exhaustive-deps

  // Debounce search — reset cursor on search/tab change
  useEffect(() => {
    const timer = setTimeout(() => { setDebouncedSearch(search); }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  // Reset + reload on tab or search change
  useEffect(() => {
    setParties([]);
    setNextCursor(null);
    setHasMore(false);
    loadParties(null, true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeTab, debouncedSearch, clientFilter]);

  const loadParties = useCallback(async (cursor = null, isReset = false) => {
    // Cancel in-flight request on filter change
    if (abortRef.current) abortRef.current.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    if (isReset) setLoading(true);
    else setLoadingMore(true);

    try {
      const response = await partyAPI.getParties(activeTab, debouncedSearch || undefined, {
        limit: PAGE_SIZE,
        cursor: cursor || undefined,
        client_company_id: clientFilter === 'all' ? undefined : clientFilter,
      });
      const d = response.data;
      const rows = d.data || [];
      const pageInfo = d.page || {};

      if (isReset) {
        setParties(rows);
      } else {
        setParties(prev => [...prev, ...rows]);
      }
      setNextCursor(pageInfo.next_cursor || null);
      setTotalCount(pageInfo.total_count || 0);
      setHasMore(pageInfo.has_more || false);
    } catch (error) {
      if (error?.name !== 'CanceledError') {
        console.error('Failed to load parties:', error);
        toast.error('Failed to load parties');
      }
    } finally {
      setLoading(false);
      setLoadingMore(false);
      setInitialLoad(false);
    }
  }, [activeTab, debouncedSearch, clientFilter]);

  // Infinite scroll handler
  const handleScroll = useCallback(() => {
    if (!scrollRef.current || !hasMore || loadingMore) return;
    const el = scrollRef.current;
    if (el.scrollTop + el.clientHeight >= el.scrollHeight - 100) {
      loadParties(nextCursor, false);
    }
  }, [hasMore, loadingMore, nextCursor, loadParties]);

  // ── INSTANT UI: Show skeleton immediately ──
  if (initialLoad) return <PageSkeleton type="list" title="Parties" />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    // Only a PAN typed now is checked here; an old PAN left untouched goes to the server as before.
    if (formData.pan !== (editParty?.pan || '') && panError(formData.pan)) { toast.error(panError(formData.pan)); return; }
    try {
      // Bank accounts go only when they were touched here: an untouched party keeps what it has.
      const { bank_accounts: bankRows, ...fields } = formData;
      const banks = banksChanged || !editParty ? { bank_accounts: partyBanksToSend(bankRows) } : {};
      const tag = async id => {
        if (!boss) return;
        try { const said = await saveClientTag('party', id, editParty?.client_company_id, partyClient); if (said) toast.success(said); }
        catch (tagError) { toast.error(words(tagError, 'Client company nahi lagi')); }
      };
      if (editParty) {
        if (returnTo && !formData.item_category_ids.length) { toast.error('Kam se kam ek item category chuniye'); return; }
        await partyAPI.updateParty(editParty.id, { ...fields, ...banks, party_type: editParty.party_type });
        toast.success('Party updated successfully!');
        await tag(editParty.id);
        if (returnTo) { navigate(returnTo.back); return; }
      } else {
        const made = await partyAPI.createParty({ ...fields, ...banks, party_type: activeTab });
        toast.success('Party created successfully!');
        await tag(made.data?.party?.id);
      }
      setShowDialog(false);
      resetForm();
      // Reset and reload after create/edit
      setParties([]);
      setNextCursor(null);
      loadParties(null, true);
    } catch (error) {
      const detail = error.response?.data?.detail;
      toast.error(typeof detail === 'string' ? detail : 'Failed to save party');
    }
  };

  const openEditDialog = (party) => {
    setEditParty(party);
    setPartyClient(party.client_company_id || NONE);
    setFormData(formOf(party));
    setBanksChanged(false);
    setShowDialog(true);
  };

  const openNewDialog = () => {
    resetForm();
    setShowDialog(true);
  };

  const resetForm = () => {
    setEditParty(null);
    setPartyClient(NONE);
    setBanksChanged(false);
    setFormData({
      party_type: activeTab,
      name: '',
      code: '',
      phone: '',
      email: '',
      address: '',
      gstin: '',
      pan: '',
      bank_accounts: [],
      opening_balance: 0,
      opening_balance_type: 'cr',
      assigned_site_id: null,
      item_category_ids: [],
    });
  };

  const getPartyIcon = (type) => {
    const pt = partyTypes.find(p => p.code === type);
    return pt ? getIconComponent(pt.icon) : Users;
  };

  const reloadTypes = async () => { const r = await partyTypeAPI.list(); setPartyTypes(r.data?.party_types || []); };

  const handleCreateType = async () => {
    if (!newTypeForm.code || !newTypeForm.label) { toast.error('Code and Label required'); return; }
    if (!newTypeForm.hisaab_model) { toast.error('Hisaab ka tareeka chuniye'); return; }
    try {
      await partyTypeAPI.create({ code: newTypeForm.code, label: newTypeForm.label, hisaab_model: newTypeForm.hisaab_model });
      toast.success('Party type created!');
      setShowNewTypeDialog(false);
      setNewTypeForm({ code: '', label: '', hisaab_model: '' });
      await reloadTypes();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to create'); }
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="parties-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">
      {/* Header */}
      <FloatCard bg="linear-gradient(145deg,#eff6ff,#dbeafe)" accent="#2563eb" shadow="37,99,235">
        <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#2563eb,#1d4ed8)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><Users style={{ width: 18, height: 18, color: '#fff' }} /></div>
            <div>
              <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Parties</h1>
              <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{totalCount} {activeTab}s · suppliers, contractors, staff, lenders</p>
            </div>
          </div>
          {hasPermission('master_party') && (
            <button onClick={openNewDialog} data-testid="new-party-btn"
              style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#2563eb,#1d4ed8)', border: 'none' }}>
              <Plus style={{ width: 13, height: 13 }} />New Party
            </button>
          )}
        </div>
      </FloatCard>

      <MastersOrderBar current="parties" />

      {returnTo && (
        <div role="status" data-testid="party-return-banner" className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3">
          <p className="text-sm font-medium text-amber-950">Aap {returnTo.label} entry se aaye hain. Is party mein item category jod kar Update dabaiye: entry wahin se khul jayegi jahan chhodi thi.</p>
          <Button type="button" variant="outline" size="sm" onClick={() => navigate(returnTo.back)} data-testid="party-return-to-entry" className="rounded-full border-amber-500 bg-white text-amber-900 hover:bg-amber-100">
            <ArrowLeft className="mr-1.5 h-4 w-4" />{returnTo.label} entry par wapas
          </Button>
        </div>
      )}

      {/* Party Type Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#2563eb" shadow="37,99,235">
          <div style={{ padding: '10px 14px', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8 }}>
            <TabsList className="flex-1 flex flex-wrap bg-slate-100/50 rounded-xl p-1" style={{ display: 'grid', gridTemplateColumns: `repeat(${partyTypes.length}, 1fr)` }}>
              {partyTypes.map(type => {
                const Icon = getIconComponent(type.icon);
                return (
                  <TabsTrigger key={type.code} value={type.code}
                    className="rounded-lg px-1.5 sm:px-3 data-[state=active]:bg-white data-[state=active]:shadow-sm"
                    data-testid={`tab-${type.code}`}>
                    <Icon className="w-4 h-4 md:mr-1" /><span className="hidden md:inline text-xs">{type.label}</span>
                  </TabsTrigger>
                );
              })}
            </TabsList>
            {hasPermission('master_party') && (
              <button onClick={() => setShowNewTypeDialog(true)} data-testid="add-party-type-btn"
                style={{ width: 32, height: 32, borderRadius: 8, border: '2px dashed #cbd5e1', background: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}
                title="Add new party type">
                <Plus style={{ width: 14, height: 14, color: '#64748b' }} />
              </button>
            )}
            <PartyTypeModelsButton types={partyTypes} canEdit={hasPermission('master_party')} onSaved={reloadTypes} />
          </div>
        </FloatCard>

        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#2563eb" shadow="37,99,235">
          <div style={{ padding: '12px 14px' }}>
            <div style={{ position: 'relative', marginBottom: 12 }}>
              <Search style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', width: 14, height: 14, color: '#94a3b8' }} />
              <input placeholder="Search parties..." value={search} onChange={(e) => setSearch(e.target.value)}
                data-testid="search-parties"
                style={{ width: '100%', height: 36, paddingLeft: 30, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none', boxSizing: 'border-box' }} />
            </div>
            {clients.length > 0 && <div style={{ marginBottom: 12 }}><ClientFilter clients={clients} value={clientFilter} onChange={setClientFilter} testId="parties-client-filter" /></div>}

          {loading ? (
            <div style={{ display: 'flex', justifyContent: 'center', padding: '24px 0' }}><div style={{ width: 28, height: 28, borderRadius: '50%', border: '3px solid rgba(37,99,235,0.2)', borderTopColor: '#2563eb', animation: 'spin 0.8s linear infinite' }} /></div>
          ) : parties.length === 0 ? (
            <div className="text-center py-12">
              <Users className="w-12 h-12 mx-auto text-slate-300 mb-3" />
              <p className="text-slate-500">No parties found</p>
            </div>
          ) : (
            <div ref={scrollRef} onScroll={handleScroll} style={{ maxHeight: 'calc(100vh - 280px)', overflowY: 'auto' }} data-testid="parties-scroll-container">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {parties.map(party => {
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
                          <ClientChip name={clientName(clients, party.client_company_id)} testId={`party-client-${party.id}`} />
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
                      <CategoryNames ids={party.item_category_ids} categories={itemCategories} testId={`party-categories-${party.id}`} />
                      {!party.item_category_ids?.length && party.party_type !== 'staff' && (
                        <p className="text-xs font-medium text-amber-700" data-testid={`party-no-categories-${party.id}`}>Koi item category nahi: challan/bill mein item nahi dikhenge</p>
                      )}
                      {party.phone && <p>{party.phone}</p>}
                      {party.gstin && <p>GSTIN: {party.gstin}</p>}
                      {partyBanksOf(party).length > 0 && (
                        <p className="break-words text-xs text-slate-600" data-testid={`party-bank-${party.id}`}>
                          {partyBankLabel(partyBanksOf(party).find(a => a.is_main) || partyBanksOf(party)[0])}{partyBanksOf(party).length > 1 ? ` (+${partyBanksOf(party).length - 1} aur)` : ''}
                        </p>
                      )}
                      {party.party_type === 'staff' && (
                        <p className="flex items-center gap-1 text-xs text-indigo-600">
                          <MapPin className="w-3 h-3" />
                          {party.assigned_site_id ? (sites || []).find(s => s.id === party.assigned_site_id)?.name || 'Assigned Site' : 'Office (Default)'}
                        </p>
                      )}
                      {party.opening_balance > 0 && (
                        <p className="font-medium">
                          Opening: {formatCurrency(party.opening_balance)} {party.opening_balance_type.toUpperCase()}
                        </p>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
            {/* Infinite scroll: skeleton loader + status */}
            {loadingMore && (
              <div style={{ display: 'flex', justifyContent: 'center', padding: '16px 0' }} data-testid="parties-loading-more">
                <div style={{ width: 24, height: 24, borderRadius: '50%', border: '3px solid rgba(37,99,235,0.2)', borderTopColor: '#2563eb', animation: 'spin 0.8s linear infinite' }} />
              </div>
            )}
            {!hasMore && parties.length > 0 && (
              <p style={{ textAlign: 'center', fontSize: 11, color: '#94a3b8', padding: '12px 0' }} data-testid="parties-end">
                {totalCount} {activeTab}(s) loaded
              </p>
            )}
            </div>
          )}
          </div>
        </FloatCard>
      </Tabs>

      {/* Party Form Modal — ReportModal wrapper only, form unchanged */}
      <ReportModal open={showDialog} onClose={() => setShowDialog(false)} title={editParty ? 'Edit Party' : 'New Party'} palette={PALETTE[0]} size="lg" testId="party-form-modal">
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
              <div className={`col-span-2 space-y-2 ${returnTo ? 'rounded-xl border border-amber-300 bg-amber-50 p-3' : ''}`} data-testid="party-item-categories-field">
                <Label>{partyKind(formData.party_type) === 'service' ? 'Service categories' : 'Item categories'}</Label>
                {returnTo && <p className="text-xs font-semibold text-amber-900" data-testid="party-categories-return-hint">Yahan category chuniye, phir neeche Update dabaiye. Aap seedha {returnTo.label} entry par laut jayenge.</p>}
                <p className="text-xs text-slate-500">Yeh party kin categories ka maal ya kaam deti hai? Challan aur bill mein sirf inhi ke items dikhenge.</p>
                <CategoryChips categories={itemCategories} kind={partyKind(formData.party_type)} value={formData.item_category_ids} onChange={(ids) => setFormData({ ...formData, item_category_ids: ids })} testId="party-item-categories" />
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
                  onChange={(e) => setFormData({ ...formData, pan: cleanPan(e.target.value) })}
                  placeholder="Optional · ABCDE1234F"
                  maxLength={12}
                  data-testid="party-pan"
                />
              </div>
              <div className="col-span-2 border-t pt-4">
                <PartyBankEditor value={formData.bank_accounts} partyName={formData.name} testId="party-banks"
                  onChange={(rows) => { setBanksChanged(true); setFormData(prev => ({ ...prev, bank_accounts: rows })); }} />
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
            {boss && <ClientPicker clients={clients} value={partyClient} onChange={setPartyClient} noneLabel="None (apna)" testId="party-client-picker"
              hint="Client Portal ke liye. Client wale staff ka naam client ko dikhta hai; baaki staff 'Other staff' dikhte hain." />}
            <div className="flex justify-end gap-3 pt-2">
              <Button type="button" variant="outline" onClick={() => setShowDialog(false)}>Cancel</Button>
              <Button type="submit" className="bg-blue-600 hover:bg-blue-700 text-white" data-testid="save-party-btn">{editParty ? 'Update' : 'Create'}</Button>
            </div>
          </form>
      </ReportModal>

      {/* New Party Type Modal */}
      <ReportModal open={showNewTypeDialog} onClose={() => setShowNewTypeDialog(false)} title="New Party Type" palette={PALETTE[1]} size="sm" testId="new-type-modal">
        <div className="space-y-4">
          <div className="space-y-2">
            <Label>Type Code *</Label>
            <Input value={newTypeForm.code} onChange={e => setNewTypeForm({ ...newTypeForm, code: e.target.value })} placeholder="e.g. electrician, transporter" data-testid="new-type-code" />
            <p className="text-xs text-slate-400">Lowercase, no spaces (auto-converted)</p>
          </div>
          <div className="space-y-2">
            <Label>Display Label *</Label>
            <Input value={newTypeForm.label} onChange={e => setNewTypeForm({ ...newTypeForm, label: e.target.value })} placeholder="e.g. Electrician, Transporter" data-testid="new-type-label" />
          </div>
          <div className="space-y-2">
            <Label>Hisaab ka tareeka *</Label>
            <HisaabPick value={newTypeForm.hisaab_model} onChange={hisaab_model => setNewTypeForm(f => ({ ...f, hisaab_model }))} testId="new-type-hisaab" />
            <p className="text-xs text-slate-400">Is type ki entry kis form mein hogi. Kharcha hamesha payment se ginta hai.</p>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setShowNewTypeDialog(false)}>Cancel</Button>
            <Button onClick={handleCreateType} className="bg-blue-600 hover:bg-blue-700 text-white" data-testid="save-type-btn">Create Type</Button>
          </div>
        </div>
      </ReportModal>
      </div>
    </div>
  );
};

export default PartiesPage;
