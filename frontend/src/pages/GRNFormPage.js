import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { inventoryAPI } from '../services/api';
import { ArrowLeft, ArrowDownToLine, Plus, Trash2, Loader2, Star } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import { SmartItemSelector, SmartSupplierSelector, SmartVehicleSelector, SmartUnitSelector } from '../components/SmartSelectors';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { usePartyIdentity, blocksEntry, PartyIdentityNotice, useCategoryJodo, entryDraft } from '../components/masters/ItemIdentity';

const GRNFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [loading, setLoading] = useState(false);
  const [draft] = useState(() => entryDraft('grn'));
  const [partyName, setPartyName] = useState(draft?.partyName || '');
  const [form, setForm] = useState(draft?.form || {
    grn_date: new Date().toISOString().split('T')[0], 
    site_id: '', 
    party_id: '', 
    vehicle_no: '', 
    remarks: '',
    items: [{ item_id: '', item_name: '', unit: '', quantity: 0, rate: 0, amount: 0 }]
  });

  const identity = usePartyIdentity(form.party_id, 'material');
  const jodo = useCategoryJodo({ formKey: 'grn', label: 'GRN', partyId: form.party_id, draft: { form, partyName } });
  const canAttach = hasPermission('masters.party.edit');
  const blocked = blocksEntry(identity.reason);
  const showLines = Boolean(form.party_id) && !identity.loading && !blocked;

  // A receipt carries only what its supplier deals in: lines of another supplier's items are dropped.
  useEffect(() => {
    if (!identity.itemIds) return;
    const kept = form.items.filter(line => !line.item_id || identity.itemIds.has(line.item_id));
    if (kept.length === form.items.length) return;
    toast.warning(`${form.items.length - kept.length} line hata di gayi: yeh supplier woh item nahi deta`);
    setForm(prev => ({ ...prev, items: kept.length ? kept : [{ item_id: '', item_name: '', unit: '', quantity: 0, rate: 0, amount: 0 }] }));
  }, [identity.itemIds]); // eslint-disable-line react-hooks/exhaustive-deps

  // Unit: the one this supplier last used for the item, else the only unit of the category; never a guess.
  const handleItemSelect = (index, item) => setForm(prev => {
    const lines = prev.items.map(line => ({ ...line }));
    if (!item) { lines[index] = { item_id: '', item_name: '', unit: '', quantity: 0, rate: 0, amount: 0 }; return { ...prev, items: lines }; }
    const symbols = (item.valid_units || []).map(u => u.symbol);
    const lastUnit = symbols.includes(item.last_rate_unit) ? item.last_rate_unit : '';
    Object.assign(lines[index], { item_id: item.id, item_name: item.name, unit: lastUnit || (symbols.length === 1 ? symbols[0] : '') });
    if (item.last_rate && lastUnit) {
      lines[index].rate = item.last_rate;
      lines[index].amount = (parseFloat(lines[index].quantity) || 0) * item.last_rate;
    }
    return { ...prev, items: lines };
  });

  const handleLineChange = (i, field, value) => {
    const lines = [...form.items];
    lines[i][field] = value;
    if (['quantity', 'rate'].includes(field)) {
      lines[i].amount = (parseFloat(lines[i].quantity) || 0) * (parseFloat(lines[i].rate) || 0);
    }
    setForm({ ...form, items: lines });
  };

  const addLine = () => setForm({ ...form, items: [...form.items, { item_id: '', item_name: '', unit: '', quantity: 0, rate: 0, amount: 0 }] });
  const removeLine = (i) => { if (form.items.length > 1) setForm({ ...form, items: form.items.filter((_, idx) => idx !== i) }); };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.site_id) { toast.error('Select a site'); return; }
    if (!form.party_id) { toast.error('Supplier chuniye'); return; }
    if (blocked) { toast.error('Is supplier par pehle item category jodiye'); return; }
    const badLine = form.items.findIndex(line => !line.item_id || !line.unit || !(parseFloat(line.quantity) > 0));
    if (badLine >= 0) { toast.error(`Line ${badLine + 1}: item, unit aur quantity teeno bhariye`); return; }
    setLoading(true);
    try {
      await inventoryAPI.createGRN(form);
      toast.success('GRN created! Stock updated.');
      navigate('/inventory');
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setLoading(false); }
  };

  const total = form.items.reduce((s, l) => s + (parseFloat(l.amount) || 0), 0);

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/inventory')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-2xl font-bold text-slate-800">Goods Received Note (GRN)</h1><p className="text-slate-500">Record incoming materials at site</p></div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Receipt Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>Date *</Label>
              <Input type="date" value={form.grn_date} onChange={(e) => setForm({ ...form, grn_date: e.target.value })} className="input-glossy" required data-testid="grn-date" />
            </div>
            <div className="space-y-2">
              <Label>Site *</Label>
              <Select value={form.site_id} onValueChange={(v) => setForm({ ...form, site_id: v })}>
                <SelectTrigger data-testid="grn-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Supplier *</Label>
              <SmartSupplierSelector
                value={form.party_id}
                initialLabel={partyName}
                onChange={(id) => setForm(prev => ({ ...prev, party_id: id || '' }))}
                onSupplierSelect={supplier => setPartyName(supplier?.name || '')}
                siteId={form.site_id}
                placeholder="Search supplier..."
                flagNoCategories
                testId="grn-party"
              />
              <p className="text-xs text-slate-500">Supplier chunte hi sirf uski categories ke items dikhenge</p>
            </div>
            <div className="space-y-2">
              <Label>Vehicle No</Label>
              <SmartVehicleSelector
                value={form.vehicle_no}
                onChange={(val) => setForm({ ...form, vehicle_no: val })}
                placeholder="Search vehicle..."
              />
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-800">Items Received</h2>
            {showLines && <Button type="button" variant="outline" size="sm" onClick={addLine} data-testid="grn-add-line"><Plus className="w-4 h-4 mr-2" />Add Item</Button>}
          </div>
          {!form.party_id && <p className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 px-5 py-8 text-center text-sm font-medium text-slate-600" data-testid="grn-choose-party-first">Pehle supplier chuniye. Uski categories ke items yahan dikhenge.</p>}
          {identity.loading && <div className="flex justify-center py-8" data-testid="grn-party-loading"><Loader2 className="h-5 w-5 animate-spin text-slate-400" /></div>}
          {blocked && <PartyIdentityNotice reason={identity.reason} canEdit={canAttach} onAttach={jodo} onOpenItems={() => navigate('/settings/items')} testId="grn-party-identity-notice" />}
          {showLines && <>
          <div className="space-y-4">
            {form.items.map((line, i) => (
              <div key={i} className="p-4 bg-slate-50 rounded-xl">
                <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                  {/* Item Selector */}
                  <div className="md:col-span-4 space-y-2">
                    <Label>Item *</Label>
                    <SmartItemSelector
                      value={line.item_id}
                      initialLabel={line.item_name}
                      onChange={(id) => handleLineChange(i, 'item_id', id)}
                      onItemSelect={(item) => handleItemSelect(i, item)}
                      supplierId={form.party_id}
                      siteId={form.site_id}
                      kind="material"
                      requireParty
                      refreshKey={identity.version}
                      onNeedCategories={canAttach ? jodo : undefined}
                      placeholder="Item chuniye..."
                      testId={`grn-item-${i}`}
                    />
                  </div>

                  {/* Unit */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Unit</Label>
                    <SmartUnitSelector
                      value={line.unit}
                      onChange={(val) => handleLineChange(i, 'unit', val)}
                      itemId={line.item_id}
                      strict
                      testId={`grn-unit-${i}`}
                    />
                  </div>

                  {/* Quantity */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Qty *</Label>
                    <Input type="number" step="0.01" value={line.quantity} onChange={(e) => handleLineChange(i, 'quantity', e.target.value)} data-testid={`grn-qty-${i}`} />
                  </div>

                  {/* Rate */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Rate</Label>
                    <div className="relative">
                      <Input type="number" step="0.01" value={line.rate} onChange={(e) => handleLineChange(i, 'rate', e.target.value)} />
                      {line.rate > 0 && form.party_id && (
                        <Star className="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-amber-400" title="Auto-filled" />
                      )}
                    </div>
                  </div>

                  {/* Amount & Delete */}
                  <div className="md:col-span-2 flex items-end justify-between">
                    <div className="text-right">
                      <span className="text-xs text-slate-500">Amount</span>
                      <p className="text-lg font-bold text-emerald-600">₹{(line.amount || 0).toLocaleString('en-IN')}</p>
                    </div>
                    {form.items.length > 1 && (
                      <Button type="button" variant="ghost" size="sm" onClick={() => removeLine(i)} className="text-red-500">
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4 pt-4 border-t flex justify-end">
            <div className="text-right">
              <span className="text-slate-500">Total Value</span>
              <p className="text-2xl font-bold text-emerald-600" data-testid="grn-total">₹{total.toLocaleString('en-IN')}</p>
            </div>
          </div>
          </>}
        </div>

        <div className="glass-card p-6">
          <Label>Remarks</Label>
          <Textarea value={form.remarks} onChange={(e) => setForm({ ...form, remarks: e.target.value })} placeholder="Notes..." rows={2} className="mt-2" />
        </div>

        <div className="flex justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/inventory')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-primary" disabled={loading || !showLines} data-testid="submit-grn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><ArrowDownToLine className="w-5 h-5 mr-2" />Receive Stock</>}
          </Button>
        </div>
      </form>
      </div>
    </div>
  );
};

export default GRNFormPage;
