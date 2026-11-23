import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { challanAPI } from '../services/api';
import { 
  ArrowLeft, Plus, Trash2, Save, Loader2, AlertCircle, Upload
} from 'lucide-react';
import PreSubmitAttachments, { uploadQueuedFiles } from '../components/PreSubmitAttachments';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Switch } from '../components/ui/switch';
import { Textarea } from '../components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';
import { SmartItemSelector, SmartPartySelector, SmartUnitSelector } from '../components/SmartSelectors';
import { CompanyChallanNoField, SystemChallanNoField, VehicleNoField, ChallanWarningDialog, challanWarning } from '../components/entry/ChallanNumbers';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { partyTypeAPI } from '../services/api';
import { usePartyIdentity, blocksEntry, PartyIdentityNotice, useCategoryJodo, entryDraft, outsideLines, OutsideLinesAlert, OUTSIDE_LINE_TEXT } from '../components/masters/ItemIdentity';
import { useEntryCategories, EntryCategoryPicker, useLastRates, LastRateHint } from '../components/masters/EntryOrder';

const blankLine = () => ({ item_id: '', item_name: '', category_id: '', category_name: '', unit: '', quantity: 0, rate: 0, amount: 0, remarks: '', wp_stage_id: '' });

const ChallanFormPage = () => {
  const navigate = useNavigate();
  const { id } = useParams();
  const isEdit = !!id;
  const { selectedSite, sites } = useSite();
  const { hasPermission } = useAuth();
  const formKey = isEdit ? `challan-edit-${id}` : 'challan';
  const [draft] = useState(() => entryDraft(formKey)); // back from "Category jodo": the form opens as it was left
  const [loading, setLoading] = useState(false);
  const [loadingData, setLoadingData] = useState(isEdit && !draft);
  
  const [formData, setFormData] = useState(() => draft || {
    challan_date: new Date().toISOString().split('T')[0],
    site_id: selectedSite?.id || '',
    party_id: '',
    party_name: '',
    party_type: 'supplier',
    company_challan_no: '',
    vehicle_no: '',
    remarks: '',
    discount_type: 'flat',
    discount_value: 0,
    transport_charge: 0,
    labour_charge: 0,
    other_charge: 0,
    gst_percent: 0,
    is_audit: false,
    category_filter: '',
    line_items: [blankLine()]
  });
  const [wpStages, setWpStages] = useState([]);
  const [queuedFiles, setQueuedFiles] = useState([]);
  const [uploadProgress, setUploadProgress] = useState(null);
  const [challanPartyTypes, setChallanPartyTypes] = useState([]);
  const [systemNo, setSystemNo] = useState('');
  const [warning, setWarning] = useState(null);
  const identity = usePartyIdentity(formData.party_id, 'material');
  const jodo = useCategoryJodo({ formKey, label: 'Challan', partyId: formData.party_id, draft: formData, photos: queuedFiles.length });
  const canAttach = hasPermission('masters.party.edit');
  const blocked = !isEdit && blocksEntry(identity.reason);
  // Party first or items first: lines are open from the start; a party without categories still stops them.
  const showLines = isEdit || !blocked;
  // A saved challan opens with its lines; a line whose item is outside the party's material categories stops the save.
  const outside = isEdit ? outsideLines(formData.line_items, identity.itemIds) : [];
  const checking = Boolean(formData.party_id) && identity.loading;
  const { options: categoryOptions, filterCategories } = useEntryCategories({ partyId: formData.party_id, identity, kind: 'material', chosenId: formData.category_filter, lines: formData.line_items });
  const lastRates = useLastRates(formData.party_id, formData.line_items);

  // A challan carries only what its party deals in: lines of another party's items are dropped.
  useEffect(() => {
    if (isEdit || !identity.itemIds) return;
    const kept = formData.line_items.filter(line => !line.item_id || identity.itemIds.has(line.item_id));
    if (kept.length === formData.line_items.length) return;
    toast.warning(`${formData.line_items.length - kept.length} line hata di gayi: yeh party woh item nahi deti`);
    setFormData(prev => ({ ...prev, line_items: kept.length ? kept : [blankLine()] }));
  }, [identity.itemIds]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    partyTypeAPI.list().then(r => setChallanPartyTypes(r.data?.party_types || [])).catch(() => {});
  }, []);

  // Fetch WP stages when site changes
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (isEdit && !draft) loadExistingChallan();
    else if (isEdit) challanAPI.getChallan(id).then(res => setSystemNo(res.data.challan?.challan_no || '')).catch(() => {});
  }, []); // eslint-disable-line

  const loadExistingChallan = async () => {
    try {
      const res = await challanAPI.getChallan(id);
      const c = res.data.challan;
      setSystemNo(c.challan_no || '');
      setFormData({
        challan_date: c.challan_date ?? new Date().toISOString().split('T')[0],
        site_id: c.site_id ?? '',
        party_id: c.party_id ?? '',
        party_name: c.party_name ?? '',
        party_type: c.party_type ?? 'supplier',
        company_challan_no: c.company_challan_no ?? '',
        vehicle_no: c.vehicle_no ?? '',
        remarks: c.remarks ?? '',
        discount_type: c.discount_type ?? 'flat',
        discount_value: c.discount_value ?? 0,
        transport_charge: c.transport_charge ?? 0,
        labour_charge: c.labour_charge ?? 0,
        other_charge: c.other_charge ?? 0,
        gst_percent: c.gst_percent ?? 0,
        is_audit: c.is_audit ?? (c.gst_percent > 0 || c.gst_amount > 0),
        category_filter: '',
        line_items: (c.line_items && c.line_items.length > 0)
          ? c.line_items.map(l => ({
              item_id: l.item_id ?? '',
              item_name: l.item_name ?? '',
              unit: l.unit ?? '',
              quantity: l.quantity ?? 0,
              rate: l.rate ?? 0,
              amount: l.amount ?? 0,
              remarks: l.remarks ?? '',
              wp_stage_id: l.wp_stage_id ?? '',
            }))
          : [{ item_id: '', item_name: '', unit: '', quantity: 0, rate: 0, amount: 0, remarks: '', wp_stage_id: '' }]
      });
    } catch { toast.error('Failed to load challan'); navigate('/challans'); }
    finally { setLoadingData(false); }
  };

  // Fetch WP stages when site changes
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    const sid = formData.site_id;
    if (sid) {
      const tkn = localStorage.getItem('token');
      fetch(`/api/work-programme/site-stages-dropdown/${sid}`, {headers: {'Authorization': `Bearer ${tkn}`}})
        .then(r => r.json()).then(d => setWpStages(d.stages || [])).catch(() => setWpStages([]));
    } else { setWpStages([]); }
  }, [formData.site_id]);

  useEffect(() => {
    if (selectedSite && !isEdit) {
      setFormData(prev => ({ ...prev, site_id: selectedSite.id }));
    }
  }, [selectedSite]);

  // Unit: the one this party last used for the item, else the only unit of the category; never a guess.
  // The party's last rate is only shown under Rate; the operator types the rate.
  const handleItemSelect = (index, item) => setFormData(prev => {
    const lines = prev.line_items.map(line => ({ ...line }));
    if (!item) { lines[index] = { ...blankLine(), wp_stage_id: lines[index].wp_stage_id || '' }; return { ...prev, line_items: lines }; }
    const symbols = (item.valid_units || []).map(u => u.symbol);
    const lastUnit = symbols.includes(item.last_rate_unit) ? item.last_rate_unit : '';
    Object.assign(lines[index], { item_id: item.id, item_name: item.name, category_id: item.category_id || '', category_name: item.category_name || '',
      unit: lastUnit || (symbols.length === 1 ? symbols[0] : '') });
    return { ...prev, line_items: lines };
  });

  const handleLineChange = (index, field, value) => {
    const newLines = [...formData.line_items];
    newLines[index][field] = value;
    
    // Auto-calculate amount
    if (field === 'quantity' || field === 'rate') {
      newLines[index].amount = (parseFloat(newLines[index].quantity) || 0) * (parseFloat(newLines[index].rate) || 0);
    }
    
    setFormData({ ...formData, line_items: newLines });
  };

  const addLine = () => setFormData(prev => ({ ...prev, line_items: [...prev.line_items, blankLine()] }));

  const removeLine = (index) => {
    if (formData.line_items.length > 1) {
      const newLines = formData.line_items.filter((_, i) => i !== index);
      setFormData({ ...formData, line_items: newLines });
    }
  };

  const calculateTotal = () => {
    return formData.line_items.reduce((sum, line) => sum + (parseFloat(line.amount) || 0), 0);
  };

  const subtotal = calculateTotal();
  const discountAmt = formData.discount_type === 'percent' ? subtotal * (parseFloat(formData.discount_value) || 0) / 100 : (parseFloat(formData.discount_value) || 0);
  const afterDiscount = subtotal - discountAmt;
  const charges = (parseFloat(formData.transport_charge) || 0) + (parseFloat(formData.labour_charge) || 0) + (parseFloat(formData.other_charge) || 0);
  const gstAmt = afterDiscount * (parseFloat(formData.gst_percent) || 0) / 100;
  const grandTotal = afterDiscount + charges + gstAmt;

  // Keep formData in sync + auto-toggle audit based on GST
  const updatePricing = (field, value) => {
    setFormData(prev => {
      const next = { ...prev, [field]: value };
      if (field === 'gst_percent') {
        const gstVal = parseFloat(value) || 0;
        next.is_audit = gstVal > 0;
      }
      return next;
    });
  };

  const handleSubmit = (e) => { e.preventDefault(); save(false); };

  const save = async (confirmDuplicate) => {
    if (!formData.site_id) { toast.error('Site chuniye'); return; }
    if (!formData.party_id) { toast.error('Party chuniye'); return; }
    if (!String(formData.company_challan_no || '').trim()) { toast.error('Company Challan No likhiye (supplier ke kaagaz par likha number)'); return; }
    if (outside.length) { toast.error(`Line ${outside[0] + 1}: yeh item is party ki category mein nahi hai`); return; }
    const badLine = formData.line_items.findIndex(line => !line.item_id || !line.unit);
    if (badLine >= 0 && !isEdit) { toast.error(`Line ${badLine + 1}: item aur unit dono chuniye`); return; }
    
    setLoading(true);
    try {
      const { category_filter, ...head } = formData;
      const submitData = { ...head, confirm_duplicate: confirmDuplicate, line_items: head.line_items.map(({ category_id, category_name, ...line }) => line), discount_amount: discountAmt, gst_amount: gstAmt, grand_total: grandTotal };
      let entityId;
      if (isEdit) {
        await challanAPI.updateChallan(id, submitData);
        toast.success('Challan updated successfully!');
        entityId = id;
      } else {
        const res = await challanAPI.createChallan(submitData);
        entityId = res.data?.challan?.id || res.data?.id;
        toast.success('Challan created successfully!');
      }

      if (queuedFiles.length > 0 && entityId) {
        setUploadProgress({ current: 0, total: queuedFiles.length });
        const result = await uploadQueuedFiles('challans', entityId, queuedFiles, (cur, tot) => {
          setUploadProgress({ current: cur, total: tot });
        });
        if (result.failed > 0) toast.warning(`${result.success} photos uploaded, ${result.failed} failed`);
        else if (result.success > 0) toast.success(`${result.success} photos attached`);
      }
      navigate('/challans');
    } catch (error) {
      const duplicate = challanWarning(error);
      if (duplicate) { setWarning(duplicate); return; }
      setWarning(null);
      const message = error.response?.data?.detail || 'Failed to create challan';
      toast.error(message);
    } finally {
      setLoading(false);
      setUploadProgress(null);
    }
  };

  if (loadingData) return <div style={{display:'flex',justifyContent:'center',alignItems:'center',height:'60vh'}}><p style={{fontSize:13,color:'#94a3b8'}}>Loading challan...</p></div>;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#eff6ff 0%,#dbeafe 50%,#f8fafc 100%)' }} data-testid="challan-form-page">
      <div className="max-w-5xl mx-auto px-4 py-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button 
          variant="ghost" 
          onClick={() => navigate('/challans')}
          data-testid="back-btn"
        >
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">{isEdit ? 'Edit Challan' : 'New Challan'}</h1>
          <p className="text-slate-500">Site: {sites?.find(s => s.id === formData.site_id)?.name || 'Neeche site chuniye'}</p>
        </div>
      </div>

      <ChallanWarningDialog warning={warning} busy={loading} onBack={() => setWarning(null)} onSaveAnyway={() => save(true)} />
      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-6">
        {isEdit && <div className="border-l-4 border-amber-400 bg-amber-50 p-4">
          <label htmlFor="challan-correction-reason" className="mb-2 block text-sm font-medium">Correction reason</label>
          <Input id="challan-correction-reason" data-testid="challan-correction-reason" required minLength={3} maxLength={500} value={formData.correction_reason || ''} onChange={e => setFormData({ ...formData, correction_reason: e.target.value })} />
          <p className="mt-2 text-xs text-amber-900" data-testid="challan-rechecking-notice">Saved corrections require checking again.</p>
        </div>}
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Challan Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="challan_date">Challan Date *</Label>
              <Input
                id="challan_date"
                type="date"
                value={formData.challan_date}
                onChange={(e) => setFormData({ ...formData, challan_date: e.target.value })}
                className="input-glossy"
                required
                data-testid="challan-date"
              />
            </div>

            <div className="space-y-2">
              <Label>Site *</Label>
              <Select value={formData.site_id || ''} disabled={isEdit} onValueChange={(v) => setFormData(prev => ({ ...prev, site_id: v }))}>
                <SelectTrigger data-testid="challan-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="party_type">Party Type</Label>
              <Select 
                value={formData.party_type} 
                onValueChange={(value) => {
                  setFormData({ ...formData, party_type: value, party_id: '', party_name: '' });
                }}
              >
                <SelectTrigger data-testid="party-type">
                  <SelectValue placeholder="Select type" />
                </SelectTrigger>
                <SelectContent>
                  {challanPartyTypes.map(pt => <SelectItem key={pt.code} value={pt.code}>{pt.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>

            <EntryCategoryPicker value={formData.category_filter} onChange={v => setFormData(prev => ({ ...prev, category_filter: v }))} options={categoryOptions} testId="challan-category-filter" />

            <div className="space-y-2">
              <Label>Supplier / Party *</Label>
              <SmartPartySelector
                value={formData.party_id}
                initialLabel={formData.party_name}
                onChange={(id) => setFormData(prev => ({ ...prev, party_id: id || '', party_name: '' }))}
                onPartySelect={s => setFormData(prev => ({ ...prev, party_name: s?.name ?? '' }))}
                partyType={formData.party_type}
                placeholder={`Search ${(formData.party_type || 'supplier').replace('_', ' ')}...`}
                flagNoCategories
                filterCategories={filterCategories}
                testId="party-select"
              />
              <p className="text-xs text-slate-500">Party chunte hi sirf uski categories ke items dikhenge</p>
            </div>

            <CompanyChallanNoField value={formData.company_challan_no} onChange={v => setFormData(prev => ({ ...prev, company_challan_no: v }))} />
            <SystemChallanNoField value={systemNo} />
            <VehicleNoField value={formData.vehicle_no} onChange={v => setFormData(prev => ({ ...prev, vehicle_no: v }))} />

            {/* Quick Note — full width, shows in challan list without clicking */}
            <div className="space-y-2 md:col-span-2">
              <Label className="flex items-center gap-2">
                Quick Note
                <span className="text-xs text-slate-400 font-normal">— dikhega list mein, click ke bina</span>
              </Label>
              <Input
                value={formData.remarks}
                onChange={(e) => setFormData({ ...formData, remarks: e.target.value })}
                placeholder="e.g. 'Cement for slab' · 'Unloading site B' · 'Extra material'"
                data-testid="challan-remarks"
                className="input-glossy"
              />
            </div>
          </div>
        </div>

        {/* Line Items */}
        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-800">Items</h2>
            {showLines && <span className="text-xs font-semibold text-slate-500" data-testid="line-count">{formData.line_items.length} item</span>}
          </div>

          {!isEdit && identity.loading && <p className="mb-3 flex items-center gap-2 text-xs text-slate-500" data-testid="challan-party-loading"><Loader2 className="h-3.5 w-3.5 animate-spin" />Party ki categories check ho rahi hain...</p>}
          {blocked && <PartyIdentityNotice reason={identity.reason} canEdit={canAttach} onAttach={jodo} onOpenItems={() => navigate('/settings/items')} testId="challan-party-identity-notice" />}
          {showLines && <>
          <OutsideLinesAlert count={outside.length} canEdit={canAttach} onAttach={jodo} testId="challan-outside-lines-alert" />
          <div className="space-y-4">
            {formData.line_items.map((line, index) => (
              <div key={index} data-testid={`challan-line-${index}`} data-outside={outside.includes(index) || undefined} className={`p-4 rounded-xl space-y-4 ${outside.includes(index) ? 'bg-red-50 ring-2 ring-red-300' : 'bg-slate-50'}`}>
                <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                  {/* Item Selector */}
                  <div className="md:col-span-4 space-y-2">
                    <Label>Item *</Label>
                    <SmartItemSelector
                      value={line.item_id}
                      initialLabel={line.item_name}
                      onChange={(id) => handleLineChange(index, 'item_id', id)}
                      onItemSelect={(item) => handleItemSelect(index, item)}
                      supplierId={formData.party_id}
                      siteId={formData.site_id}
                      kind="material"
                      categoryId={formData.category_filter || undefined}
                      refreshKey={identity.version}
                      onNeedCategories={canAttach ? jodo : undefined}
                      placeholder="Item chuniye..."
                      testId={`line-item-${index}`}
                    />
                    {outside.includes(index) && <p className="text-xs font-semibold text-red-700" data-testid={`line-outside-${index}`}>{OUTSIDE_LINE_TEXT}</p>}
                  </div>

                  {/* Unit Selector */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Unit</Label>
                    <SmartUnitSelector
                      value={line.unit}
                      onChange={(val) => handleLineChange(index, 'unit', val)}
                      itemId={line.item_id}
                      strict
                      testId={`line-unit-${index}`}
                    />
                  </div>

                  {/* Construction Stage */}
                  {wpStages.length > 0 && (
                    <div className="md:col-span-2 space-y-2">
                      <Label>Stage</Label>
                      <Select value={line.wp_stage_id || ''} onValueChange={(v) => handleLineChange(index, 'wp_stage_id', v)}>
                        <SelectTrigger className="h-10" data-testid={`line-stage-${index}`}><SelectValue placeholder="Select stage" /></SelectTrigger>
                        <SelectContent>
                          {wpStages.map(s => <SelectItem key={s.id} value={s.id}>{s.stage_name}</SelectItem>)}
                        </SelectContent>
                      </Select>
                    </div>
                  )}

                  {/* Quantity */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Quantity</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={line.quantity}
                      onChange={(e) => handleLineChange(index, 'quantity', e.target.value)}
                      data-testid={`line-qty-${index}`}
                    />
                  </div>

                  {/* Rate */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Rate</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={line.rate}
                      onChange={(e) => handleLineChange(index, 'rate', e.target.value)}
                      data-testid={`line-rate-${index}`}
                    />
                    <LastRateHint last={formData.party_id && line.item_id ? lastRates[line.item_id] : null} testId={`line-last-rate-${index}`} />
                  </div>

                  {/* Amount */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Amount</Label>
                    <div className="h-10 px-3 py-2 bg-slate-100 rounded-md font-medium text-slate-800">
                      ₹{(line.amount || 0).toLocaleString('en-IN')}
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between">
                  <Input
                    value={line.remarks}
                    onChange={(e) => handleLineChange(index, 'remarks', e.target.value)}
                    placeholder="Item remarks (optional)"
                    className="max-w-md"
                    data-testid={`line-remarks-${index}`}
                  />
                  <div className="flex items-center gap-4">
                    {formData.line_items.length > 1 && (
                      <Button 
                        type="button" 
                        variant="ghost" 
                        size="sm"
                        onClick={() => removeLine(index)}
                        className="text-red-500 hover:text-red-600"
                        data-testid={`remove-line-${index}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
          <Button type="button" variant="outline" onClick={addLine} data-testid="add-line-btn"
            className="mt-4 h-11 w-full border-2 border-dashed border-teal-300 bg-teal-50/60 font-semibold text-teal-800 transition-colors hover:border-teal-500 hover:bg-teal-50">
            <Plus className="w-4 h-4 mr-2" />Add Item
          </Button>

          <div className="mt-6 pt-4 border-t border-slate-200">
            <h3 className="text-sm font-semibold text-slate-700 mb-3">Pricing Breakdown</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-3">
              <div className="space-y-1">
                <Label className="text-xs">Discount</Label>
                <div className="flex gap-1">
                  <Select value={formData.discount_type || 'flat'} onValueChange={v => updatePricing('discount_type', v)}>
                    <SelectTrigger className="w-16 h-8 text-xs"><SelectValue /></SelectTrigger>
                    <SelectContent><SelectItem value="flat">Flat</SelectItem><SelectItem value="percent">%</SelectItem></SelectContent>
                  </Select>
                  <Input type="number" className="h-8 text-xs" value={formData.discount_value || ''} onChange={e => updatePricing('discount_value', e.target.value)} placeholder="0" data-testid="discount-value" />
                </div>
              </div>
              <div className="space-y-1"><Label className="text-xs">Transport</Label><Input type="number" className="h-8 text-xs" value={formData.transport_charge || ''} onChange={e => updatePricing('transport_charge', e.target.value)} placeholder="0" data-testid="transport-charge" /></div>
              <div className="space-y-1"><Label className="text-xs">Labour Charge</Label><Input type="number" className="h-8 text-xs" value={formData.labour_charge || ''} onChange={e => updatePricing('labour_charge', e.target.value)} placeholder="0" data-testid="labour-charge" /></div>
              <div className="space-y-1"><Label className="text-xs">Other Charge</Label><Input type="number" className="h-8 text-xs" value={formData.other_charge || ''} onChange={e => updatePricing('other_charge', e.target.value)} placeholder="0" data-testid="other-charge" /></div>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-3">
              <div className="space-y-1"><Label className="text-xs">GST %</Label><Input type="number" className="h-8 text-xs" value={formData.gst_percent || ''} onChange={e => updatePricing('gst_percent', e.target.value)} placeholder="0" data-testid="gst-percent" /></div>
              <div className="flex items-center gap-2 sm:col-span-2 pt-4">
                <Switch
                  id="is-audit"
                  checked={formData.is_audit}
                  onCheckedChange={(checked) => setFormData(prev => ({ ...prev, is_audit: checked }))}
                  data-testid="audit-toggle"
                />
                <Label htmlFor="is-audit" className="text-xs cursor-pointer">
                  {formData.is_audit ? (
                    <span className="text-emerald-600 font-medium">Audit Challan</span>
                  ) : (
                    <span className="text-slate-500">Non-Audit Challan</span>
                  )}
                </Label>
              </div>
            </div>
            <div className="text-right space-y-1 text-sm">
              <div className="flex justify-end gap-8"><span className="text-slate-500">Subtotal</span><span className="font-medium">₹{subtotal.toLocaleString('en-IN')}</span></div>
              {discountAmt > 0 && <div className="flex justify-end gap-8"><span className="text-red-500">Discount</span><span className="text-red-600">-₹{discountAmt.toLocaleString('en-IN')}</span></div>}
              {charges > 0 && <div className="flex justify-end gap-8"><span className="text-slate-500">Charges</span><span>+₹{charges.toLocaleString('en-IN')}</span></div>}
              {gstAmt > 0 && <div className="flex justify-end gap-8"><span className="text-slate-500">GST</span><span>+₹{gstAmt.toLocaleString('en-IN')}</span></div>}
              <div className="flex justify-end gap-8 pt-2 border-t"><span className="text-slate-700 font-semibold">Grand Total</span><span className="text-2xl font-bold text-slate-800" data-testid="total-amount">₹{grandTotal.toLocaleString('en-IN')}</span></div>
            </div>
          </div>
          </>}
        </div>

        {/* Pre-submit Attachments */}
        <PreSubmitAttachments files={queuedFiles} setFiles={setQueuedFiles} siteId={formData.site_id} />

        {/* Upload Progress */}
        {uploadProgress && (
          <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center" data-testid="upload-progress">
            <div className="bg-white rounded-2xl p-8 shadow-2xl text-center max-w-xs w-full mx-4">
              <Loader2 className="w-10 h-10 animate-spin text-teal-500 mx-auto mb-4" />
              <p className="text-lg font-semibold text-slate-800">Uploading Photos</p>
              <p className="text-sm text-slate-500 mt-1">{uploadProgress.current} of {uploadProgress.total}</p>
              <div className="mt-4 h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="h-full bg-teal-500 rounded-full transition-all" style={{ width: `${(uploadProgress.current / uploadProgress.total) * 100}%` }} />
              </div>
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="flex items-center justify-end gap-4">
          <Button 
            type="button" 
            variant="outline"
            onClick={() => navigate('/challans')}
          >
            Cancel
          </Button>
          <Button 
            type="submit" 
            className="btn-glossy-accent"
            disabled={loading || !showLines || checking || outside.length > 0}
            data-testid="submit-challan-btn"
          >
            {loading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <>
                <Save className="w-5 h-5 mr-2" />
                Submit Challan
              </>
            )}
          </Button>
        </div>
      </form>
      </div>
    </div>
  );
};

export default ChallanFormPage;
