import React, { useState, useEffect } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { billAPI, partyTypeAPI, bankAPI } from '../services/api';
import { formatLedgerMoney as formatCurrency } from '../components/ledger/ledgerFormat';
import { BillLineIdentity } from '../components/ledger/BillLineIdentity';
import { ScopedControl } from '../components/access/ScopedControl';
import { priceBillLine, priceBill } from '../components/ledger/billPricing';
import { useBillTypes } from '../hooks/useMasterTypes';
import { ArrowLeft, Plus, Trash2, Save, Loader2, Upload } from 'lucide-react';
import PreSubmitAttachments, { uploadQueuedFiles } from '../components/PreSubmitAttachments';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Switch } from '../components/ui/switch';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import { SmartPartySelector } from '../components/SmartSelectors';
import { PartyBankSelect } from '../components/parties/PartyBankAccounts';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { usePartyIdentity, blocksEntry, PartyIdentityNotice, useCategoryJodo, entryDraft, outsideLines, OutsideLinesAlert } from '../components/masters/ItemIdentity';
import { useEntryCategories, EntryCategoryPicker, useLastRates, LastRateHint } from '../components/masters/EntryOrder';
import { BillChallanLines, BillSourceChallanLine, ChallanWarningDialog, blankChallanRef, cleanChallanRefs, challanWarning } from '../components/entry/ChallanNumbers';

const blankLine = () => ({ item_id: '', item_name: '', category_id: '', category_name: '', track_inventory: true, description: '', unit: '', quantity: 1, rate: 0, amount: 0, tax_percent: 0, tax_amount: 0, total_amount: 0, wp_stage_id: '' });
const BUILT_IN_BILL_TYPES = ['supplier_bill', 'subcontractor_bill', 'labour_bill', 'staff_claim', 'office_expense', 'site_transfer_bill'];
const api = axios.create({ baseURL: process.env.REACT_APP_BACKEND_URL });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const BillFormPage = () => {
  const { id } = useParams();
  const isEdit = !!id;
  const [searchParams] = useSearchParams();
  const adjustmentOf = !isEdit ? searchParams.get('adjustment_of') : null;
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const existing = isEdit || !!adjustmentOf; // a saved bill keeps its lines exactly as they were entered
  const formKey = isEdit ? `bill-edit-${id}` : adjustmentOf ? `bill-adjust-${adjustmentOf}` : 'bill';
  const [draft] = useState(() => entryDraft(formKey)); // back from "Category jodo": the form opens as it was left
  const [loading, setLoading] = useState(false);
  const [loadingData, setLoadingData] = useState(existing && !draft);
  const [formData, setFormData] = useState(() => draft || {
    bill_date: new Date().toISOString().split('T')[0], 
    bill_type: 'supplier_bill',
    site_id: '', 
    party_id: '', 
    party_type: 'supplier', 
    due_date: '', 
    remarks: '',
    discount_type: 'flat',
    discount_value: 0,
    transport_charge: 0,
    labour_charge: 0,
    other_charge: 0,
    retention_amount: 0,
    withholding_amount: 0,
    gst_percent: 0,
    is_audit: false,
    party_bank_account_id: '',
    pay_from_bank_account_id: '',
    category_filter: '',
    challan_refs: [blankChallanRef()],
    line_items: [blankLine()]
  });
  const [warning, setWarning] = useState(null);
  const [companyBanks, setCompanyBanks] = useState([]);
  const [keptPartyBank, setKeptPartyBank] = useState(null);
  const fromChallan = Boolean(formData.source_challan_id); // made by Convert to bill: its numbers come from that challan
  const identity = usePartyIdentity(formData.party_id);
  const canAttach = hasPermission('masters.party.edit');
  const blocked = !existing && blocksEntry(identity.reason);
  // Party first or items first: lines are open from the start; a party without categories still stops them.
  const showLines = existing || !blocked;
  // A saved bill opens with its lines; a line whose item is outside the party's categories stops the save.
  const outside = existing ? outsideLines(formData.line_items, identity.itemIds).filter(i => !adjustmentOf || Number(formData.line_items[i].quantity) !== 0) : [];
  const checking = Boolean(formData.party_id) && identity.loading;
  const { options: categoryOptions, filterCategories } = useEntryCategories({ partyId: formData.party_id, identity, chosenId: formData.category_filter, lines: formData.line_items });
  const lastRates = useLastRates(formData.party_id, formData.line_items);

  // A bill carries only what its party deals in: lines of another party's items are dropped.
  useEffect(() => {
    if (existing || !identity.itemIds) return;
    const kept = formData.line_items.filter(line => !line.item_id || identity.itemIds.has(line.item_id));
    if (kept.length === formData.line_items.length) return;
    toast.warning(`${formData.line_items.length - kept.length} line hata di gayi: yeh party woh item nahi deti`);
    setFormData(prev => ({ ...prev, line_items: kept.length ? kept : [blankLine()] }));
  }, [identity.itemIds]); // eslint-disable-line react-hooks/exhaustive-deps
  const [wpStages, setWpStages] = useState([]);
  const [queuedFiles, setQueuedFiles] = useState([]);
  const [uploadProgress, setUploadProgress] = useState(null); // { current, total }
  const jodo = useCategoryJodo({ formKey, label: 'Bill', partyId: formData.party_id, draft: formData, photos: queuedFiles.length });
  const [billPartyTypes, setBillPartyTypes] = useState([]);

  useEffect(() => {
    partyTypeAPI.list().then(r => setBillPartyTypes(r.data?.party_types || [])).catch(() => {});
    bankAPI.getBankAccounts().then(r => setCompanyBanks((r.data.bank_accounts || r.data.accounts || []).filter(b => (b.status || 'active') === 'active'))).catch(() => {});
  }, []);

  useEffect(() => {
    if (existing && !draft) loadBill();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadBill = async () => {
    try {
      const res = await billAPI.getBill(id || adjustmentOf);
      const b = res.data.bill;
      if (!adjustmentOf) setKeptPartyBank(b.party_bank || null);
      setFormData({
        bill_date: adjustmentOf ? new Date().toISOString().slice(0, 10) : b.bill_date ?? '',
        adjustment_of_bill_id: adjustmentOf || null,
        source_challan_id: adjustmentOf ? null : b.source_challan_id || null,
        challan_refs: adjustmentOf ? [blankChallanRef()] : b.source_challan_id
          ? (b.challan_refs || []).map(r => ({ company_challan_no: r.company_challan_no || '', system_challan_no: r.system_challan_no || '', vehicle_no: r.vehicle_no || '' }))
          : b.challan_refs?.length
          ? b.challan_refs.map(r => ({ company_challan_no: r.company_challan_no || '', vehicle_no: r.vehicle_no || '' })) : [blankChallanRef()],
        bill_type: b.bill_type ?? 'supplier_bill',
        site_id: b.site_id ?? '',
        party_id: b.party_id ?? '',
        party_type: b.party_type ?? 'supplier',
        party_name: b.party_name ?? '',
        due_date: b.due_date ?? '',
        remarks: b.remarks ?? '',
        discount_type: b.discount_type ?? 'flat',
        discount_value: adjustmentOf ? 0 : b.discount_value ?? 0,
        transport_charge: adjustmentOf ? 0 : b.transport_charge ?? 0,
        labour_charge: adjustmentOf ? 0 : b.labour_charge ?? 0,
        other_charge: adjustmentOf ? 0 : b.other_charge ?? 0,
        retention_amount: adjustmentOf ? 0 : b.retention_amount ?? 0,
        withholding_amount: adjustmentOf ? 0 : b.withholding_amount ?? 0,
        gst_percent: b.gst_percent ?? 0,
        is_audit: b.is_audit ?? (b.gst_percent > 0 || b.gst_amount > 0),
        party_bank_account_id: b.party_bank?.id ?? '',
        pay_from_bank_account_id: b.pay_from_bank_account_id ?? '',
        category_filter: '',
        line_items: (b.line_items && b.line_items.length > 0) ? b.line_items.map(l => ({
          item_id: l.item_id ?? '',
          item_name: l.item_name ?? '',
          track_inventory: l.track_inventory ?? Boolean(l.item_id),
          legacy_text: !l.item_id && Boolean(l.item_name),
          description: l.description ?? '',
          unit: l.unit ?? '',
          quantity: adjustmentOf ? 0 : l.quantity ?? 0,
          rate: l.rate ?? 0,
          amount: adjustmentOf ? 0 : l.amount ?? 0,
          tax_percent: l.tax_percent ?? 0,
          tax_amount: adjustmentOf ? 0 : l.tax_amount ?? 0,
          total_amount: adjustmentOf ? 0 : l.total_amount ?? l.amount ?? 0,
          wp_stage_id: l.wp_stage_id ?? ''
        })) : [blankLine()]
      });
    } catch { toast.error('Failed to load bill'); navigate('/bills'); }
    finally { setLoadingData(false); }
  };

  // FIX D019: Use dynamic bill types from hook
  const { billTypes: dynBillTypes } = useBillTypes();
  const getPartyTypeForBillType = (billType) => {
    const dynMatch = dynBillTypes.find(bt => bt.code === billType);
    if (dynMatch && dynMatch.party_type) return dynMatch.party_type;
    const map = { 
      supplier_bill: 'supplier', 
      subcontractor_bill: 'subcontractor', 
      labour_bill: 'labour_contractor', 
      staff_claim: 'staff', 
      office_expense: 'supplier' 
    };
    return map[billType] || 'supplier';
  };

  const handleBillTypeChange = (type) => {
    const pt = getPartyTypeForBillType(type);
    setFormData({ ...formData, bill_type: type, party_type: pt, party_id: '', party_name: '', party_bank_account_id: '' });
  };

  // Fetch WP stages when site changes — auto-select Unstaged as default
  useEffect(() => {
    if (formData.site_id) {
      api.get(`/api/work-programme/site-stages-dropdown/${formData.site_id}`).then(r => {
        const stages = r.data?.stages || [];
        setWpStages(stages);
        // Auto-select default (Unstaged) for all line items that don't have a stage
        const defaultStage = stages.find(s => s.is_default);
        if (defaultStage) {
          setFormData(prev => ({
            ...prev,
            line_items: prev.line_items.map(li => li.wp_stage_id ? li : { ...li, wp_stage_id: defaultStage.id })
          }));
        }
      }).catch(() => setWpStages([]));
    } else { setWpStages([]); }
  }, [formData.site_id]);

  // The item decides the line: a service item never keeps stock; the unit is the one this party last used, else the category's only unit.
  // The party's last rate is only shown under Rate; the operator types the rate.
  const handleItemSelect = (index, item) => setFormData(prev => {
    const lines = [...prev.line_items];
    if (!item) { lines[index] = { ...blankLine(), wp_stage_id: lines[index].wp_stage_id || '' }; return { ...prev, line_items: lines }; }
    const symbols = (item.valid_units || []).map(u => u.symbol);
    const lastUnit = symbols.includes(item.last_rate_unit) ? item.last_rate_unit : '';
    const line = { ...lines[index], item_id: item.id, item_name: item.name, legacy_text: false, category_id: item.category_id || '', category_name: item.category_name || '',
      track_inventory: item.category_kind !== 'service', unit: lastUnit || (symbols.length === 1 ? symbols[0] : '') };
    lines[index] = { ...line, ...priceBillLine(line) };
    return { ...prev, line_items: lines };
  });

  const handleLineChange = (index, field, value) => setFormData(prev => {
    const lines = prev.line_items.map(line => ({ ...line }));
    lines[index][field] = value;
    if (['quantity', 'rate', 'tax_percent'].includes(field)) Object.assign(lines[index], priceBillLine(lines[index]));
    return { ...prev, line_items: lines };
  });

  const addLine = () => setFormData(prev => ({ ...prev, line_items: [...prev.line_items, { ...blankLine(), wp_stage_id: wpStages.find(st => st.is_default)?.id || '' }] }));

  const removeLine = (i) => { 
    if (formData.line_items.length > 1) {
      setFormData({ ...formData, line_items: formData.line_items.filter((_, idx) => idx !== i) }); 
    }
  };

  const { subtotal, lineTax, discountAmt, charges, gstAmt, grandTotal } = priceBill(formData);

  const updatePricing = (field, value) => setFormData(prev => {
    const next = { ...prev, [field]: value };
    if (field === 'gst_percent') next.is_audit = (parseFloat(value) || 0) > 0;
    return next;
  });

  const handleSubmit = (e) => { e.preventDefault(); save(false); };

  const save = async (confirmWarnings) => {
    if (!formData.site_id) { toast.error('Select a site'); return; }
    if (!formData.party_id) { toast.error('Select a party'); return; }
    if (blocked) { toast.error('Is party par pehle item category jodiye'); return; }
    if (outside.length) { toast.error(`Line ${outside[0] + 1}: yeh item is party ki category mein nahi hai`); return; }
    const badLine = formData.line_items.findIndex(line => !line.item_name.trim() || (!line.legacy_text && (!line.item_id || !line.unit)));
    if (badLine >= 0) { toast.error(`Line ${badLine + 1}: item aur unit dono chuniye`); return; }
    const challans = cleanChallanRefs(formData.challan_refs);
    if (!fromChallan && challans.bad >= 0) { toast.error(`Challan line ${challans.bad + 1}: Company Challan No likhiye, ya line hata dijiye`); return; }
    const sourceLine = fromChallan ? formData.challan_refs?.[0] : null;
    if (sourceLine && !String(sourceLine.company_challan_no || '').trim()) { toast.error('Company Challan No likhiye'); return; }
    const sourceRefs = sourceLine ? [{ company_challan_no: sourceLine.company_challan_no.trim(), system_challan_no: String(sourceLine.system_challan_no || '').trim(), vehicle_no: String(sourceLine.vehicle_no || '').trim() }] : null;
    setLoading(true);
    try {
      const { category_filter, challan_refs, source_challan_id, ...head } = formData;
      const payload = { ...head, ...(fromChallan ? (sourceRefs ? { challan_refs: sourceRefs, confirm_challan_warnings: confirmWarnings } : {}) : { challan_refs: challans.refs, confirm_challan_warnings: confirmWarnings }), line_items: head.line_items.map(({ legacy_text, category_id, category_name, ...line }) => ({ ...line, ...priceBillLine(line) })), subtotal, discount_amount: discountAmt, gst_amount: gstAmt, tax_amount: lineTax + gstAmt, total_amount: subtotal, grand_total: grandTotal };
      if (adjustmentOf) payload.line_items = payload.line_items.filter(line => Number(line.quantity) !== 0);
      payload.party_bank_account_id = formData.party_bank_account_id || null;
      payload.pay_from_bank_account_id = formData.pay_from_bank_account_id || null;
      let entityId = id;
      if (isEdit) { await billAPI.updateBill(id, payload); toast.success('Bill updated!'); }
      else {
        const res = await billAPI.createBill(payload);
        entityId = res.data?.bill?.id || res.data?.id;
        toast.success('Bill created!');
      }

      // Upload queued files after entity creation
      if (queuedFiles.length > 0 && entityId) {
        setUploadProgress({ current: 0, total: queuedFiles.length });
        const result = await uploadQueuedFiles('bills', entityId, queuedFiles, (cur, tot) => {
          setUploadProgress({ current: cur, total: tot });
        });
        if (result.failed > 0) {
          toast.warning(`${result.success} photos uploaded, ${result.failed} failed — retry from bill details`);
        } else if (result.success > 0) {
          toast.success(`${result.success} photos attached`);
        }
      }
      navigate('/bills');
    } catch (e) {
      const found = challanWarning(e);
      setWarning(found);
      if (!found) toast.error(e.response?.data?.detail || 'Failed to save bill');
    }
    finally { setLoading(false); setUploadProgress(null); }
  };

  if (loadingData) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>;

  return (
    <div className="min-w-0 min-h-screen" style={{ background: 'linear-gradient(160deg,#fff1f2 0%,#fce7f3 50%,#f8fafc 100%)' }} data-testid="bill-form-page">
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/bills')} data-testid="back-btn">
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">{isEdit ? 'Edit Bill' : 'New Bill'}</h1>
          <p className="text-slate-500">{isEdit ? 'Update bill details' : 'Create a new bill entry'}</p>
        </div>
      </div>

      <ChallanWarningDialog warning={warning} busy={loading} onBack={() => setWarning(null)} onSaveAnyway={() => save(true)} />
      <form onSubmit={handleSubmit} className="space-y-6">
        {(isEdit || adjustmentOf) && <div className="border-l-4 border-amber-400 bg-amber-50 p-4">
          <label htmlFor="bill-correction-reason" className="mb-2 block text-sm font-medium">{adjustmentOf ? 'Additional receipt adjustment reason' : 'Correction reason'}</label>
          <Input id="bill-correction-reason" data-testid="bill-correction-reason" required minLength={3} maxLength={500} value={formData.correction_reason || ''} onChange={e => setFormData({ ...formData, correction_reason: e.target.value })} />
          <p className="mt-2 text-xs text-amber-900" data-testid="bill-rechecking-notice">Saved corrections require checking again.</p>
        </div>}
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Bill Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>Bill Type *</Label>
              <Select value={formData.bill_type} onValueChange={handleBillTypeChange}>
                <SelectTrigger data-testid="bill-type"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="supplier_bill">Supplier Bill</SelectItem>
                  <SelectItem value="subcontractor_bill">Subcontractor Bill</SelectItem>
                  <SelectItem value="labour_bill">Labour Bill</SelectItem>
                  <SelectItem value="staff_claim">Staff Claim</SelectItem>
                  <SelectItem value="office_expense">Office Expense</SelectItem>
                  {dynBillTypes.filter(bt => bt.is_active && bt.party_type !== 'lender' && !BUILT_IN_BILL_TYPES.includes(bt.code)).map(bt => <SelectItem key={bt.code} value={bt.code} data-testid={`bill-type-option-${bt.code}`}>{bt.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Bill Date *</Label>
              <Input 
                type="date" 
                value={formData.bill_date} 
                onChange={(e) => setFormData({ ...formData, bill_date: e.target.value })} 
                className="input-glossy" 
                required 
                data-testid="bill-date" 
              />
            </div>

            <div className="space-y-2">
              <Label>Site *</Label>
              <Select value={formData.site_id} onValueChange={(v) => setFormData({ ...formData, site_id: v })}>
                <SelectTrigger data-testid="bill-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Party Type *</Label>
              <Select value={formData.party_type} onValueChange={(v) => setFormData({ ...formData, party_type: v, party_id: '', party_name: '', party_bank_account_id: '' })}>
                <SelectTrigger data-testid="bill-party-type"><SelectValue placeholder="Select party type" /></SelectTrigger>
                <SelectContent>
                  {billPartyTypes.map(pt => <SelectItem key={pt.code} value={pt.code}>{pt.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>

            <EntryCategoryPicker value={formData.category_filter} onChange={v => setFormData(prev => ({ ...prev, category_filter: v }))} options={categoryOptions} testId="bill-category-filter" />

            <div className="space-y-2">
              <Label>Party / Supplier *</Label>
              <SmartPartySelector
                value={formData.party_id}
                initialLabel={formData.party_name}
                onChange={(id) => setFormData(prev => ({ ...prev, party_id: id || '', party_name: '', party_bank_account_id: '' }))}
                onPartySelect={p => setFormData(prev => ({ ...prev, party_name: p?.name ?? '' }))}
                partyType={formData.party_type}
                placeholder={`Search ${formData.party_type.replace('_', ' ')}...`}
                flagNoCategories
                filterCategories={filterCategories}
                testId="bill-party"
              />
              <p className="text-xs text-slate-500">Party chunte hi sirf uski categories ke items aur services dikhenge</p>
            </div>

            <div className="space-y-2">
              <Label>Due Date</Label>
              <Input 
                type="date" 
                value={formData.due_date} 
                onChange={(e) => setFormData({ ...formData, due_date: e.target.value })} 
                className="input-glossy" 
                data-testid="bill-due-date" 
              />
            </div>

            <PartyBankSelect partyId={formData.party_id} partyName={formData.party_name} value={formData.party_bank_account_id} kept={keptPartyBank} autoMain={!isEdit}
              label="Party ka bank account (payment is account me jayega)" testId="bill-party-bank"
              onChange={(accountId) => setFormData(prev => ({ ...prev, party_bank_account_id: accountId }))} />

            {companyBanks.length > 0 && (
              <div className="space-y-2" data-testid="bill-pay-from-field">
                <Label>Company ka bank account (payment yahan se hoga) <span className="text-xs font-normal text-slate-400">(optional)</span></Label>
                <Select value={formData.pay_from_bank_account_id || 'none'} onValueChange={(v) => v && setFormData(prev => ({ ...prev, pay_from_bank_account_id: v === 'none' ? '' : v }))}>
                  <SelectTrigger data-testid="bill-pay-from"><SelectValue placeholder="Account chuniye" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none" data-testid="bill-pay-from-option-none">-- Koi nahi --</SelectItem>
                    {companyBanks.map(b => <SelectItem key={b.id} value={b.id} data-testid={`bill-pay-from-option-${b.id}`}>{b.bank_name} - {(b.account_no || '').slice(-4)}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            )}

            {/* Quick Note — full width, shows in bill list without clicking */}
            <div className="space-y-2 md:col-span-2">
              <Label className="flex items-center gap-2">
                Quick Note
                <span className="text-xs text-slate-400 font-normal">— dikhega list mein, click ke bina</span>
              </Label>
              <Input
                value={formData.remarks}
                onChange={(e) => setFormData({ ...formData, remarks: e.target.value })}
                placeholder="e.g. 'Iron for slab work' · 'Advance against PO 12' · 'Site A cement'"
                data-testid="bill-remarks"
                className="input-glossy"
              />
            </div>
          </div>
        </div>

        {fromChallan ? (formData.challan_refs?.[0]
          ? <BillSourceChallanLine line={formData.challan_refs[0]} onChange={line => setFormData(prev => ({ ...prev, challan_refs: [line] }))} />
          : null
        ) : <BillChallanLines lines={formData.challan_refs || []} onChange={lines => setFormData(prev => ({ ...prev, challan_refs: lines }))} />}

        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-800">Line Items</h2>
            {showLines && <span className="text-xs font-semibold text-slate-500" data-testid="line-count">{formData.line_items.length} item</span>}
          </div>

          {!existing && identity.loading && <p className="mb-3 flex items-center gap-2 text-xs text-slate-500" data-testid="bill-party-loading"><Loader2 className="h-3.5 w-3.5 animate-spin" />Party ki categories check ho rahi hain...</p>}
          {blocked && <PartyIdentityNotice reason={identity.reason} canEdit={canAttach} onAttach={jodo} onOpenItems={() => navigate('/settings/items')} testId="bill-party-identity-notice" />}
          {showLines && <>
          <OutsideLinesAlert count={outside.length} canEdit={canAttach} onAttach={jodo} testId="bill-outside-lines-alert" />
          <div className="space-y-4">
            {formData.line_items.map((line, i) => (
              <div key={i} data-testid={`bill-line-${i}`} data-outside={outside.includes(i) || undefined} className={`p-4 rounded-xl space-y-4 ${outside.includes(i) ? 'bg-red-50 ring-2 ring-red-300' : 'bg-slate-50'}`}>
                <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                  <ScopedControl as={BillLineIdentity} policy={{ action: 'local' }} line={line} index={i} partyId={formData.party_id} siteId={formData.site_id} categoryId={formData.category_filter}
                    refreshKey={identity.version} onNeedCategories={canAttach ? jodo : undefined} outside={outside.includes(i)}
                    onChange={(field, value) => handleLineChange(i, field, value)} onItem={item => handleItemSelect(i, item)} />

                  {/* Construction Stage */}
                  {wpStages.length > 0 && (
                    <div className="md:col-span-2 space-y-2">
                      <Label>Stage</Label>
                      <Select value={line.wp_stage_id || ''} onValueChange={(v) => handleLineChange(i, 'wp_stage_id', v)}>
                        <SelectTrigger className="h-10" data-testid={`line-stage-${i}`}><SelectValue placeholder="Select stage" /></SelectTrigger>
                        <SelectContent>
                          {wpStages.map(s => <SelectItem key={s.id} value={s.id}>{s.stage_name}{s.is_default ? ' (Default)' : ''}</SelectItem>)}
                        </SelectContent>
                      </Select>
                    </div>
                  )}

                  {/* Quantity */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Qty</Label>
                    <Input 
                      type="number" 
                      step="0.01" 
                      value={line.quantity} 
                      onChange={(e) => handleLineChange(i, 'quantity', e.target.value)} 
                      data-testid={`line-qty-${i}`} 
                    />
                  </div>

                  {/* Rate */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Rate</Label>
                    <Input 
                      type="number" 
                      step="0.01" 
                      value={line.rate} 
                      onChange={(e) => handleLineChange(i, 'rate', e.target.value)} 
                      data-testid={`line-rate-${i}`} 
                    />
                    <LastRateHint last={formData.party_id && line.item_id ? lastRates[line.item_id] : null} testId={`line-last-rate-${i}`} />
                  </div>

                  {/* Tax % */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Tax %</Label>
                    <Input 
                      type="number" 
                      step="0.01" 
                      value={line.tax_percent} 
                      onChange={(e) => handleLineChange(i, 'tax_percent', e.target.value)} 
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between pt-2">
                  <span className="text-sm text-slate-500">
                    Amt: ₹{(line.amount || 0).toLocaleString('en-IN')} + Tax: ₹{(line.tax_amount || 0).toLocaleString('en-IN')}
                  </span>
                  <div className="flex items-center gap-4">
                    <span className="text-lg font-semibold text-slate-800">
                      ₹{(line.total_amount || 0).toLocaleString('en-IN')}
                    </span>
                    {formData.line_items.length > 1 && (
                      <Button type="button" variant="ghost" size="sm" onClick={() => removeLine(i)} className="text-red-500">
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
                  <Input type="number" className="h-8 text-xs" value={formData.discount_value !== undefined && formData.discount_value !== null ? formData.discount_value : ''} onChange={e => updatePricing('discount_value', e.target.value)} placeholder="0" data-testid="bill-discount-value" />
                </div>
              </div>
              <div className="space-y-1"><Label className="text-xs">Transport</Label><Input type="number" className="h-8 text-xs" value={String(formData.transport_charge ?? '')} onChange={e => updatePricing('transport_charge', e.target.value)} placeholder="0" data-testid="bill-transport" /></div>
              <div className="space-y-1"><Label className="text-xs">Labour Charge</Label><Input type="number" className="h-8 text-xs" value={String(formData.labour_charge ?? '')} onChange={e => updatePricing('labour_charge', e.target.value)} placeholder="0" data-testid="bill-labour" /></div>
              <div className="space-y-1"><Label className="text-xs">Other Charge</Label><Input type="number" className="h-8 text-xs" value={String(formData.other_charge ?? '')} onChange={e => updatePricing('other_charge', e.target.value)} placeholder="0" data-testid="bill-other" /></div>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-3">
              <div className="space-y-1"><Label className="text-xs">GST %</Label><Input type="number" className="h-8 text-xs" value={String(formData.gst_percent ?? '')} onChange={e => updatePricing('gst_percent', e.target.value)} placeholder="0" data-testid="bill-gst-percent" /></div>
              <div className="flex items-center gap-2 sm:col-span-2 pt-4">
                <Switch
                  id="bill-is-audit"
                  checked={formData.is_audit}
                  onCheckedChange={(checked) => setFormData(prev => ({ ...prev, is_audit: checked }))}
                  data-testid="bill-audit-toggle"
                />
                <Label htmlFor="bill-is-audit" className="text-xs cursor-pointer">
                  {formData.is_audit ? (
                    <span className="text-emerald-600 font-medium">Audit Bill</span>
                  ) : (
                    <span className="text-slate-500">Non-Audit Bill</span>
                  )}
                </Label>
              </div>
            </div>
            {['supplier', 'labour', 'labour_contractor', 'subcontractor'].includes(formData.party_type) && <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 border-t py-4" data-testid="bill-liability-fields">
              <div className="space-y-1"><Label htmlFor="bill-retention-amount">Retention held</Label><Input id="bill-retention-amount" data-testid="bill-retention-amount" type="number" min="0" step="0.01" value={formData.retention_amount} onChange={e => setFormData(p => ({ ...p, retention_amount: Number(e.target.value) || 0 }))} /></div>
              <div className="space-y-1"><Label htmlFor="bill-withholding-amount">Tax withheld</Label><Input id="bill-withholding-amount" data-testid="bill-withholding-amount" type="number" min="0" step="0.01" value={formData.withholding_amount} onChange={e => setFormData(p => ({ ...p, withholding_amount: Number(e.target.value) || 0 }))} /></div>
              <p data-testid="bill-initial-payable" className="sm:col-span-2 text-sm font-semibold">Initial payable: {formatCurrency(grandTotal - Number(formData.retention_amount || 0) - Number(formData.withholding_amount || 0))}</p>
            </div>}
            <div className="text-right space-y-1 text-sm">
              <div className="flex justify-end gap-8"><span className="text-slate-500">Subtotal</span><span className="font-medium">₹{subtotal.toLocaleString('en-IN')}</span></div>
              {lineTax > 0 && <div className="flex justify-end gap-8"><span className="text-slate-500">Line Tax</span><span>+₹{lineTax.toLocaleString('en-IN')}</span></div>}
              {discountAmt > 0 && <div className="flex justify-end gap-8"><span className="text-red-500">Discount</span><span className="text-red-600">-₹{discountAmt.toLocaleString('en-IN')}</span></div>}
              {charges > 0 && <div className="flex justify-end gap-8"><span className="text-slate-500">Charges</span><span>+₹{charges.toLocaleString('en-IN')}</span></div>}
              {gstAmt > 0 && <div className="flex justify-end gap-8"><span className="text-slate-500">GST</span><span>+₹{gstAmt.toLocaleString('en-IN')}</span></div>}
              <div className="flex justify-end gap-8 pt-2 border-t"><span className="text-slate-700 font-semibold">Grand Total</span><span className="text-2xl font-bold text-pink-600" data-testid="bill-total">₹{grandTotal.toLocaleString('en-IN')}</span></div>
            </div>
          </div>
          </>}
        </div>

        {/* Pre-submit Attachments */}
        {!isEdit && (
          <PreSubmitAttachments files={queuedFiles} setFiles={setQueuedFiles} siteId={formData.site_id} />
        )}

        {/* Upload Progress Overlay */}
        {uploadProgress && (
          <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center" data-testid="upload-progress">
            <div className="bg-white rounded-2xl p-8 shadow-2xl text-center max-w-xs w-full mx-4">
              <Loader2 className="w-10 h-10 animate-spin text-teal-500 mx-auto mb-4" />
              <p className="text-lg font-semibold text-slate-800">Uploading Photos</p>
              <p className="text-sm text-slate-500 mt-1">
                {uploadProgress.current} of {uploadProgress.total}
              </p>
              <div className="mt-4 h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="h-full bg-teal-500 rounded-full transition-all" style={{ width: `${(uploadProgress.current / uploadProgress.total) * 100}%` }} />
              </div>
            </div>
          </div>
        )}

        <div className="flex items-center justify-end gap-4">
          <Button data-testid="cancel-bill-button" type="button" variant="outline" onClick={() => navigate('/bills')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-secondary" disabled={loading || !showLines || checking || outside.length > 0} data-testid="submit-bill-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />{isEdit ? 'Update Bill' : 'Create Bill'}</>}
          </Button>
        </div>
      </form>
      </div>
    </div>
  );
};

export default BillFormPage;
