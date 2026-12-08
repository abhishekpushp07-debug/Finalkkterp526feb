/**
 * Detailed Transaction Reports Page
 * Canonical logic: /app/memory/canonical_logic.md
 * Every report maps exactly to its sidebar module with proper ERP-aware filters.
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { formatDate } from '../services/api';
import { formatReportMoney as formatCurrency } from '../services/reportMoney';
import { usePartyTypes } from '../hooks/useMasterTypes';
import { FileText, Receipt, CreditCard, Wallet, TrendingUp, Package, ChevronRight, ChevronDown, ChevronUp, Loader2, Filter, ArrowLeftRight, BookOpen, IndianRupee, BarChart3, X, Users, PiggyBank } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, SectionLabel, PALETTE } from '../components/Theme.jsx';
import { ReportShell } from '../components/ReportShell.jsx';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { searchItemOptions } from '../components/masters/masterSearch';
import PeriodDropdown from '../components/PeriodDropdown';
import { SourcePositionReport, SourceRecordLink } from '../components/reports/SourcePositionReport';
import { SectionReportView } from '../components/reports/SectionReportView';
import { registerView } from '../components/reports/registerReportConfig';
import { useOpenParam } from '../hooks/useOpenParam';
import { todayIST } from '../utils/istDate';
import { exportSummaryDetail } from '../components/reports/rangeExportKit';
import { canPermission } from '../services/pagePolicies';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

/* ─────────── Date presets (Indian FY) ─────────── */
const today = () => todayIST();
const fmtD = d => `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const DATE_PRESETS = [
  { key:'this_fy',  label:'This FY',     get:() => { const n=new Date(),s=new Date(n.getMonth()>=3?n.getFullYear():n.getFullYear()-1,3,1); return {from:fmtD(s),to:today()}; }},
  { key:'this_cy',  label:'This Year',   get:() => ({from:`${new Date().getFullYear()}-01-01`,to:today()})},
  { key:'last_2y',  label:'Last 2 Yrs', get:() => { const d=new Date(); d.setFullYear(d.getFullYear()-2); return {from:fmtD(d),to:today()}; }},
  { key:'last_3y',  label:'Last 3 Yrs', get:() => { const d=new Date(); d.setFullYear(d.getFullYear()-3); return {from:fmtD(d),to:today()}; }},
  { key:'all',      label:'All Time',   get:() => ({from:'',to:''})},
  { key:'custom',   label:'Custom',     get:() => null},
];

/* ─────────── Report meta (icon + palette per report) ─────────── */
const REPORT_META = {
  bills:                  { icon: Receipt,       palIdx: 4 },
  payments:               { icon: CreditCard,    palIdx: 6 },
  receipts:               { icon: TrendingUp,    palIdx: 3 },
  challans:               { icon: FileText,      palIdx: 8 },
  'other-expenses':       { icon: Wallet,        palIdx: 2 },
  'total-expense':        { icon: Wallet,        palIdx: 2 }, // keep both keys
  roznamcha:              { icon: BookOpen,      palIdx: 5 },
  'salary-payments':      { icon: Users,         palIdx: 7 },
  'other-income':         { icon: IndianRupee,   palIdx: 3 },
  'site-transfers':       { icon: ArrowLeftRight,palIdx: 9 },
  'p2-deals':             { icon: BarChart3,     palIdx: 1 },
  loans:                  { icon: PiggyBank,     palIdx: 8 },
  'fd-bg':                { icon: IndianRupee,   palIdx: 5 },
  'inventory-transactions':{ icon: Package,      palIdx: 0 },
};

/* ─────────── Bill/Challan type options ─────────── */
const BILL_TYPES = [
  { value:'supplier_bill',     label:'Supplier Bill'     },
  { value:'subcontractor_bill',label:'Subcontractor Bill'},
  { value:'labour_bill',       label:'Labour Bill'       },
  { value:'staff_claim',       label:'Staff Claim'       },
  { value:'office_expense',    label:'Office Expense'    },
  { value:'site_transfer_bill',label:'Site Transfer Bill'},
];
const PAYMENT_MODES = [
  { value:'cash',  label:'Cash'  },
  { value:'bank',  label:'Bank'  },
  { value:'upi',   label:'UPI'   },
  { value:'cheque',label:'Cheque'},
  { value:'neft',  label:'NEFT'  },
  { value:'rtgs',  label:'RTGS'  },
];
const TRANSFER_STATUSES = [
  { value:'pending',    label:'Requested / Approved' },
  { value:'in_transit', label:'In Transit'  },
  { value:'completed',  label:'Received'    },
  { value:'cancelled',  label:'Cancelled'   },
];
const P2_STATUSES      = [{ value:'OPEN',label:'Open' },{ value:'CLOSED',label:'Closed' },{ value:'CANCELLED',label:'Cancelled' }];
const P2_TXN_TYPES     = [{ value:'deals',label:'Deals' },{ value:'receipts',label:'Receipts (Money In)' },{ value:'expenses',label:'Expenses (Money Out)' }];
const LOAN_TXN_TYPES   = [{ value:'loans',label:'Loan Master' },{ value:'disbursements',label:'Disbursements' },{ value:'payments',label:'Repayments' },{ value:'schedule',label:'Interest Schedule' }];
const LOAN_STATUSES    = [{ value:'active',label:'Active' },{ value:'closed',label:'Closed' }];
const FD_STATUSES      = [{ value:'ACTIVE',label:'Active' },{ value:'MATURED',label:'Matured' },{ value:'CLOSED',label:'Closed' }];
const BG_STATUSES      = [{ value:'ACTIVE',label:'Active' },{ value:'EXPIRED',label:'Expired' },{ value:'ENCASHED',label:'Encashed' }];
const FD_BG_TYPES      = [{ value:'all',label:'FD + BG (All)' },{ value:'fd',label:'Fixed Deposits only' },{ value:'bg',label:'Bank Guarantees only' }];
const EXPENSE_REPORT_IDS = new Set(['other-expenses', 'total-expense']); // D05 catalog id + its old alias
// Elite source reports count their entries; D05's `total` key is its money total (kept for old readers).
const recordCount = d => d.sections?.summary?.entry_count ?? d.total ?? 0;
const EXPENSE_TYPES    = [
  { value:'supplier_bills', label:'Bills' },
  { value:'payments',     label:'Independent payments' },
  { value:'daily_kharch', label:'Daily Kharch' },
  { value:'salary',       label:'Salary (earned)' },
  { value:'wallet',       label:'Wallet / Roznamcha' },
  { value:'commission',   label:'P2 Commission' },
  { value:'bg_charges',   label:'BG Charges' },
  { value:'government',   label:'Govt deductions' },
  { value:'fd_loss',      label:'FD loss' },
  { value:'interest',     label:'Loan Interest' },
];
const CHALLAN_STATUSES = [
  { value:'pending',  label:'Pending'   },
  { value:'approved', label:'Approved'  },
  { value:'converted',label:'Converted' },
];
const INV_TXN_TYPES    = [
  { value:'GRN',        label:'GRN (Inward)'    },
  { value:'Consumption',label:'Consumption'      },
  { value:'Transfer',   label:'Transfer'         },
  { value:'Adjustment', label:'Adjustment'       },
];

/* ─────────── Skip fields when rendering card detail ─────────── */
const SKIP_KEYS = new Set(['id','company_id','project_id','site_id','party_id','created_by','updated_by','checked_by','bank_account_id','source_challan_id','transfer_id','attachments','staff_id','slip_id','source_site_id','destination_site_id','lender_party_id','lender_bank_id','loan_id','office_site_id','counterparty_party_id','p2_deal_id','cash_wallet_id','source_wallet_entry_id','custody_site_id','reversal_of','office_site_name','roznamcha_entry_id','wallet_id','reverses_expense_id','reversal_id','reverses_entry_id']);
const MONEY_KEYS = new Set(['amount','total_amount','grand_total','subtotal','discount_amount','gst_amount','tax_amount','net_amount','gross_amount','tds_deduction','gst_deduction','retention_deduction','other_deduction','bill_amount','commission_amount','net_receivable_amount','pending_amount','received_total','allocation_interest','allocation_principal','interest_due_final','interest_due_system','declared_commission','over_received_amount','amount_received','advance_recovered_on_slip','selected_site_share']);

const FIELD_LABELS = { challan_no: 'System Challan No', company_challan_no: 'Company Challan No', vehicle_no: 'Vehicle No' };
const fieldValue = (k, v, card) => {
  if (typeof v === 'number' && MONEY_KEYS.has(k)) return formatCurrency(v);
  if (k === 'commission_rate_or_amount' && typeof v === 'number') return card.commission_type === 'PERCENT' ? `${v}%` : formatCurrency(v);
  if (typeof v === 'boolean') return v ? 'Yes' : 'No';
  if (/_at$/.test(k) && typeof v === 'string' && v.length > 10) return new Date(v).toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  if ((/_date$/.test(k) || k === 'position_as_of') && /^\d{4}-\d{2}-\d{2}$/.test(v)) return formatDate(v);
  return String(v);
};

/* ─────────── Transaction card ─────────── */
const OPEN_TYPES = { bills: 'bill', payments: 'payment', challans: 'challan', receipts: 'receipt' };
// The card's headline facts; the screen and the Excel / PDF file read the same ones.
const cardFacts = card => {
  const refNo   = (card.source_type === 'bill' && card.bill_no)||card.challan_no||card.bill_no||card.payment_no||card.expense_no||card.receipt_no||card.transfer_no||card.deal_no||card.txn_no||card.pay_no||card.entry_no||(card.id||'').slice(0,8)||'';
  const date    = card.challan_date||card.bill_date||card.payment_date||card.expense_date||card.entry_date||card.receipt_date||card.transfer_date||card.deal_date||card.income_date||card.txn_date||card.period_end_date||'';
  const amount  = typeof card.register_amount === 'number' ? card.register_amount : card.grand_total||card.total_amount||card.amount||card.amount_received||card.net_amount||card.bill_amount||card.interest_due_final||0;
  const minus   = card.entry === 'reversal' || card.entry === 'refund';
  const party   = card.party_name||card.staff_name||card.counterparty_name||card.paid_to||'';
  const site    = card.site_name||(card.source_site_name&&card.destination_site_name?`${card.source_site_name} → ${card.destination_site_name}`:'')||card.site_split||'';
  const module  = (card.expense_module||card.txn_type_display||(card.pay_no ? [card.entry, card.salary_month].filter(Boolean).join(' · ') : '')||(card.kind === 'reversal' ? 'reversal' : '')||(minus ? card.entry : '')||'').replace(/_/g,' ');
  const bank    = card.mode === 'cash' ? 'Cash' : card.bank_display || '';
  return { refNo, date, amount, minus, party, site, module, bank };
};

const TxnCard = ({ card, reportId }) => {
  const [exp, setExp] = useState(false);
  const meta = REPORT_META[reportId] || REPORT_META.bills;
  const pal  = PALETTE[meta.palIdx] || PALETTE[0];
  const Icon = meta.icon;

  const mainFields = Object.entries(card).filter(([k]) => !SKIP_KEYS.has(k) && !Array.isArray(card[k]) && typeof card[k] !== 'object');
  const lineItems  = card.line_items || card.items || [];
  const { refNo, date, amount, minus, party, site, module, bank } = cardFacts(card);
  const isUnchk = card.checked_status === 'unchecked';
  const isRejected = card.checked_status === 'rejected';
  const cardId  = card.id || card.source_id;
  const openType = card.original_source_type || card.source_type || OPEN_TYPES[reportId];

  return (
    <div data-testid={`txn-card-${cardId}`} style={{ borderRadius:14, background:minus?'#fff1f2':'#fff', border:`1px solid ${minus?'rgba(244,63,94,0.25)':`rgba(${pal.shadow},0.12)`}`, borderLeft:`4px solid ${minus?'#f43f5e':pal.accent}`, boxShadow:`0 2px 8px rgba(${pal.shadow},0.07)`, overflow:'hidden', transition:'box-shadow 0.15s' }}
      onMouseEnter={e=>e.currentTarget.style.boxShadow=`0 4px 16px rgba(${pal.shadow},0.14)`}
      onMouseLeave={e=>e.currentTarget.style.boxShadow=`0 2px 8px rgba(${pal.shadow},0.07)`}>
      <button type="button" onClick={()=>setExp(!exp)} style={{ width:'100%',display:'flex',alignItems:'center',justifyContent:'space-between',padding:'12px 16px',background:'none',border:'none',cursor:'pointer',textAlign:'left' }}>
        <div style={{ display:'flex',alignItems:'center',gap:12,flex:1,minWidth:0 }}>
          <div style={{ width:34,height:34,borderRadius:10,background:`linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`,display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0,boxShadow:`0 3px 8px rgba(${pal.shadow},0.22)` }}>
            <Icon style={{ width:15,height:15,color:'#fff' }}/>
          </div>
          <div style={{ flex:1,minWidth:0 }}>
            <div style={{ display:'flex',alignItems:'center',gap:8 }}>
              <p style={{ fontSize:13,fontWeight:800,color:'#0f172a',margin:0 }}>{refNo || '—'}</p>
              {module && <span data-testid={`txn-card-${cardId}-kind`} style={{ fontSize:8,fontWeight:800,padding:'1px 7px',borderRadius:20,background:minus?'rgba(244,63,94,0.12)':`rgba(${pal.shadow},0.1)`,color:minus?'#be123c':pal.accent,textTransform:'capitalize' }}>{module}</span>}
              {card.cancelled && <span data-testid={`txn-card-${cardId}-cancelled`} style={{ fontSize:8,fontWeight:800,padding:'1px 7px',borderRadius:20,background:'#e2e8f0',color:'#475569',textDecoration:'line-through' }}>cancelled</span>}
              {card.in_register_total === false && <span data-testid={`txn-card-${cardId}-internal`} style={{ fontSize:8,fontWeight:800,padding:'1px 7px',borderRadius:20,background:'#f1f5f9',color:'#64748b' }}>internal · not in total</span>}
            </div>
            <p style={{ fontSize:10,color:'#64748b',margin:'2px 0 0',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap' }}>
              {date && formatDate(date)}
              {site && <> · {site}</>}
              {party && <> · {party}</>}
              {reportId === 'payments' && bank && <span data-testid={`txn-card-${cardId}-bank`}> · {bank}</span>}
            </p>
            {card.reversal_link && <p data-testid={`txn-card-${cardId}-link`} style={{ fontSize:10,fontWeight:700,color:minus?'#be123c':'#64748b',margin:'2px 0 0' }}>{card.reversal_link}</p>}
          </div>
        </div>
        <div style={{ display:'flex',alignItems:'center',gap:10,flexShrink:0,marginLeft:12 }}>
          <div style={{ textAlign:'right' }}>
            <p data-testid={`txn-card-${cardId}-amount`} style={{ fontSize:14,fontWeight:900,color:typeof amount==='number'&&amount<0?'#be123c':pal.accent,margin:0,fontVariantNumeric:'tabular-nums' }}>{typeof amount==='number'?formatCurrency(amount):amount||'—'}</p>
            {card.checked_status && (
              <span style={{ fontSize:8,fontWeight:800,padding:'1px 6px',borderRadius:20,background:isRejected?'rgba(225,29,72,0.1)':isUnchk?'rgba(217,119,6,0.1)':'rgba(5,150,105,0.1)',color:isRejected?'#e11d48':isUnchk?'#d97706':'#059669' }}>{card.checked_status}</span>
            )}
          </div>
          {exp ? <ChevronUp style={{ width:13,height:13,color:'#94a3b8' }}/> : <ChevronRight style={{ width:13,height:13,color:'#94a3b8' }}/>}
        </div>
      </button>

      {exp && (
        <div style={{ padding:'12px 16px 14px',borderTop:`1px solid rgba(${pal.shadow},0.07)`,background:`rgba(${pal.shadow},0.02)` }}>
          {OPEN_TYPES[reportId] && <div style={{ marginBottom:10 }}><SourceRecordLink type={openType} id={card.original_source_id || card.source_id || card.id} testId={`txn-card-${cardId}-open`} /></div>}
          <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(140px,1fr))',gap:'8px 12px' }}>
            {mainFields.map(([k,v])=> v!==null && v!==undefined && v!=='' && (
              <div key={k} style={{ padding:'4px 0' }}>
                <p style={{ fontSize:8,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',margin:'0 0 2px',fontWeight:700 }}>{FIELD_LABELS[k] || k.replace(/_/g,' ')}</p>
                <p style={{ fontSize:12,fontWeight:MONEY_KEYS.has(k)?800:600,color:MONEY_KEYS.has(k)?pal.accent:'#1e293b',margin:0 }}>
                  {fieldValue(k, v, card)}
                </p>
              </div>
            ))}
          </div>
          {lineItems.length>0 && (
            <div style={{ marginTop:12 }}>
              <p style={{ fontSize:9,fontWeight:800,color:pal.accent,textTransform:'uppercase',letterSpacing:'0.1em',margin:'0 0 6px' }}>Line Items ({lineItems.length})</p>
              <div style={{ overflowX:'auto',borderRadius:8,border:`1px solid rgba(${pal.shadow},0.1)` }}>
                <table style={{ width:'100%',borderCollapse:'collapse',fontSize:11 }}>
                  <thead><tr style={{ background:`rgba(${pal.shadow},0.05)` }}>
                    {Object.keys(lineItems[0]).filter(k=>!k.startsWith('_')&&k!=='item_id'&&k!=='id').map(k=>(
                      <th key={k} style={{ padding:'6px 10px',fontSize:8,fontWeight:800,color:pal.accent,textTransform:'uppercase',letterSpacing:'0.1em',textAlign:MONEY_KEYS.has(k)?'right':'left',whiteSpace:'nowrap' }}>{k.replace(/_/g,' ')}</th>
                    ))}
                  </tr></thead>
                  <tbody>{lineItems.map((li,i)=>(
                    <tr key={i} style={{ background:i%2===0?'#fff':`rgba(${pal.shadow},0.02)`,borderTop:`1px solid rgba(${pal.shadow},0.05)` }}>
                      {Object.entries(li).filter(([k])=>!k.startsWith('_')&&k!=='item_id'&&k!=='id').map(([k,v])=>(
                        <td key={k} style={{ padding:'6px 10px',color:MONEY_KEYS.has(k)?pal.accent:'#1e293b',fontWeight:MONEY_KEYS.has(k)?700:500,textAlign:MONEY_KEYS.has(k)?'right':'left' }}>
                          {typeof v==='number'&&MONEY_KEYS.has(k)?formatCurrency(v):String(v??'')}
                        </td>
                      ))}
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

/* ─────────── FilterPanel — generic, configurable per-report ─────────── */
const LABEL = { fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' };
const Pick = ({ label, options, value, onChange, all, testId }) => <div><label style={LABEL}>{label}</label>
  <MultiSelectDropdown options={options} selected={value||[]} onChange={onChange} placeholder={all} allLabel={all} data-testid={testId} /></div>;
// Payments: total of every bank (and Cash) for the filters on screen; the same rows go in the Excel / PDF summary.
const BankTotals = ({ rows, pal }) => <div data-testid="detailed-bank-totals" style={{ display:'flex',flexWrap:'wrap',gap:8 }}>
  {rows.map((b, i) => <span key={b.bank_account_id || 'cash'} data-testid={`detailed-bank-total-${i}`} style={{ fontSize:11,fontWeight:700,padding:'5px 10px',borderRadius:10,background:'#fff',border:`1px solid rgba(${pal.shadow},0.2)`,color:'#334155' }}>{b.bank_account} · {b.count} · <b style={{ color:pal.accent }}>{formatCurrency(b.amount)}</b></span>)}</div>;
const FilterPanel = ({ reportId, sites, filters, setFilters, onApply, pal }) => {
  const [showAdvanced, setShowAdvanced] = useState(false);

  // Dynamic option lists
  const [parties, setParties]         = useState([]);
  const [categories, setCategories]   = useState([]);
  const [staffList, setStaffList]     = useState([]);
  const [itemList, setItemList]       = useState([]);
  const [incomeSrcs, setIncomeSrcs]   = useState([]);
  const [rozCats, setRozCats]         = useState([]);
  const [banks, setBanks]             = useState([]);
  // FIX CM-C002: Use dynamic party types from hook
  const { partyTypes: hookPT } = usePartyTypes();
  const dynPartyTypes = [...hookPT.map(pt => ({ value: pt.code, label: pt.label })), { value: 'other', label: 'Other' }];

  // Load dynamic options based on report type
  useEffect(() => {
    const load = async () => {
      try {
        if (['bills','challans'].includes(reportId)) {
          // Party type depends on bill_type selection; default suppliers
          const ptypes = filters.bill_types?.length
            ? filters.bill_types.map(bt => bt==='supplier_bill'?'supplier':bt==='subcontractor_bill'?'subcontractor':bt==='labour_bill'?'labour_contractor':bt==='staff_claim'?'staff':'')
            : ['supplier'];
          const unique = [...new Set(ptypes.filter(Boolean))];
          const r = await api.get('/api/detailed-reports/filter-options/party-types', { params: { party_type: unique[0] } });
          setParties(r.data.parties || []);
        }
        if (reportId === 'payments') {
          const ptypes = filters.party_types?.length ? filters.party_types : [];
          const [r, b] = await Promise.all([api.get('/api/detailed-reports/filter-options/party-types', ptypes.length ? { params: { party_type: ptypes[0] } } : {}), api.get('/api/bank-accounts').catch(() => ({ data: {} }))]);
          setParties(r.data.parties || []); setBanks(b.data.accounts || []);
        }
        if (reportId === 'p2-deals') {
          const r = await api.get('/api/detailed-reports/filter-options/party-types');
          setParties(r.data.parties || []);
        }
        if (EXPENSE_REPORT_IDS.has(reportId)) {
          const r = await api.get('/api/detailed-reports/filter-options/expense-categories');
          setCategories(r.data.categories || []);
        }
        if (reportId === 'roznamcha') {
          const r = await api.get('/api/detailed-reports/filter-options/roznamcha-categories');
          setRozCats(r.data.categories || []);
        }
        if (reportId === 'salary-payments') {
          const r = await api.get('/api/detailed-reports/filter-options/staff');
          setStaffList(r.data.staff || []);
        }
        if (reportId === 'other-income') {
          const r = await api.get('/api/detailed-reports/filter-options/income-sources');
          setIncomeSrcs(r.data.sources || []);
        }
        if (reportId === 'inventory-transactions') {
          const r = await api.get('/api/detailed-reports/filter-options/items');
          setItemList(r.data.items || []);
        }
      } catch (e) { /* silent */ }
    };
    load();
  }, [reportId, filters.bill_types, filters.party_types]);

  const siteOptions   = (sites||[]).map(s=>({ value:s.id, label:s.name }));
  const partyOptions  = parties.map(p=>({ value:p.id, label:p.name }));
  const staffOptions  = staffList.map(s=>({ value:s.id, label:`${s.name}${s.designation?` (${s.designation})`:''}` }));
  const itemOptions   = itemList.map(i=>({ value:i.id, label:`${i.name}${i.unit?` (${i.unit})`:''}` }));
  const rozCatOptions = rozCats.map(c=>({ value:c, label:c }));
  const srcOptions    = incomeSrcs.map(s=>({ value:s, label:s.replace(/_/g,' ').replace(/\b\w/g,l=>l.toUpperCase()) }));
  const bankOptions   = banks.map(b=>({ value:b.id, label:`${b.bank_name||b.account_name||'Bank'}${b.account_no ? ` - ${String(b.account_no).slice(-4)}` : ''}` }));

  const setF = (key, val) => setFilters(f => ({ ...f, [key]: val }));

  const accentBtn = (active) => ({
    fontSize:10, fontWeight:800, padding:'4px 12px', borderRadius:20, border:'none', cursor:'pointer',
    background: active ? pal.accent : 'rgba(0,0,0,0.05)',
    color: active ? '#fff' : '#64748b',
    boxShadow: active ? `0 2px 6px rgba(${pal.shadow},0.25)` : 'none',
    transition: 'all 0.12s',
  });

  return (
    <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139" style={{ overflow: 'visible' }}>
      <div style={{ padding:'14px 16px', display:'flex', flexDirection:'column', gap:12 }}>

        {/* Row 1: Period Dropdown */}
        <div style={{ display:'flex',alignItems:'center',gap:10,flexWrap:'wrap' }}>
          <label style={{ fontSize:9,color:'#94a3b8',fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em',flexShrink:0 }}>Period</label>
          <div style={{ minWidth:220 }} data-testid="detailed-filter-period">
            <PeriodDropdown
              value={filters.periodObj || { key: filters.datePreset, label: 'This FY', from: filters.date_from, to: filters.date_to }}
              onChange={(r) => setFilters(f => ({ ...f, date_from: r.from||'', date_to: r.to||'', datePreset: r.key, periodObj: r }))}
              accent={pal.accent}
              shadow={pal.shadow}
            />
          </div>
          {filters.date_from && (
            <span style={{ fontSize:9,fontWeight:700,color:pal.accent,padding:'3px 10px',borderRadius:20,background:`rgba(${pal.shadow},0.08)` }}>
              {filters.date_from} → {filters.date_to||'Today'}
            </span>
          )}
        </div>

        {/* Row 2: Core filters */}
        <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill,minmax(200px,1fr))', gap:10 }}>

          {/* Sites — ALL reports */}
          <div>
            <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>
              {reportId==='site-transfers' ? 'Any Site' : 'Site'}
            </label>
            <MultiSelectDropdown
              options={siteOptions} selected={filters.site_ids||[]}
              onChange={v=>setF('site_ids',v)}
              placeholder="All Sites" allLabel="All Sites"
              data-testid="detailed-filter-site"
            />
          </div>

          {/* Bill Type (bills + challans) */}
          {['bills','challans'].includes(reportId) && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>
                {reportId==='bills' ? 'Bill Type' : 'Challan Type'}
              </label>
              <MultiSelectDropdown
                options={BILL_TYPES} selected={filters.bill_types||[]}
                onChange={v=>setF('bill_types',v)}
                placeholder="All Types" allLabel="All Types"
              />
            </div>
          )}

          {/* Party (bills, challans, payments, p2) */}
          {['bills','challans','payments','p2-deals'].includes(reportId) && partyOptions.length > 0 && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Party</label>
              <MultiSelectDropdown
                options={partyOptions} selected={filters.party_ids||[]}
                onChange={v=>setF('party_ids',v)}
                placeholder="All Parties" allLabel="All Parties"
                data-testid="detailed-filter-party"
              />
            </div>
          )}

          {/* Party Type, Payment Mode and Bank (payments) */}
          {reportId === 'payments' && <>
            <Pick label="Party Type" options={dynPartyTypes} value={filters.party_types} onChange={v=>setF('party_types',v)} all="All Types" testId="detailed-filter-party-type" />
            <Pick label="Payment Mode" options={PAYMENT_MODES} value={filters.payment_modes} onChange={v=>setF('payment_modes',v)} all="All Modes" testId="detailed-filter-payment-mode" />
            <Pick label="Bank" options={bankOptions} value={filters.bank_ids} onChange={v=>setF('bank_ids',v)} all="All Banks" testId="detailed-filter-bank" />
          </>}

          {/* Challan Status (challans) */}
          {reportId === 'challans' && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Challan Status</label>
              <MultiSelectDropdown
                options={CHALLAN_STATUSES} selected={filters.challan_status||[]}
                onChange={v=>setF('challan_status',v)}
                placeholder="All Statuses" allLabel="All Statuses"
              />
            </div>
          )}

          {/* Expense Type (D05 Other Expenses) */}
          {EXPENSE_REPORT_IDS.has(reportId) && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Expense Type</label>
              <MultiSelectDropdown
                options={EXPENSE_TYPES} selected={filters.expense_types||[]}
                onChange={v=>setF('expense_types',v)}
                placeholder="All Types" allLabel="All Types" data-testid="detailed-filter-expense-type"
              />
            </div>
          )}

          {/* Category (roznamcha) */}
          {reportId === 'roznamcha' && rozCatOptions.length > 0 && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Category</label>
              <MultiSelectDropdown
                options={rozCatOptions} selected={filters.categories||[]}
                onChange={v=>setF('categories',v)}
                placeholder="All Categories" allLabel="All Categories"
              />
            </div>
          )}

          {/* Staff (salary-payments) */}
          {reportId === 'salary-payments' && staffOptions.length > 0 && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Staff</label>
              <MultiSelectDropdown
                options={staffOptions} selected={filters.staff_ids||[]}
                onChange={v=>setF('staff_ids',v)}
                placeholder="All Staff" allLabel="All Staff"
              />
            </div>
          )}

          {/* Month (salary-payments) */}
          {reportId === 'salary-payments' && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Salary Month</label>
              <input type="month" data-testid="detailed-salary-month" value={filters.month||''} onChange={e=>setF('month',e.target.value)}
                style={{ height:38,padding:'0 10px',fontSize:12,border:'1.5px solid #e2e8f0',borderRadius:8,outline:'none',width:'100%',boxSizing:'border-box' }}/>
            </div>
          )}

          {/* Income Source (other-income) */}
          {reportId === 'other-income' && srcOptions.length > 0 && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Income Source</label>
              <MultiSelectDropdown
                options={srcOptions} selected={filters.income_sources||[]}
                onChange={v=>setF('income_sources',v)}
                placeholder="All Sources" allLabel="All Sources"
              />
            </div>
          )}

          {/* From Site + To Site (site-transfers) */}
          {reportId === 'site-transfers' && (
            <>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>From Site</label>
                <MultiSelectDropdown
                  options={siteOptions} selected={filters.source_sites||[]}
                  onChange={v=>setF('source_sites',v)}
                  placeholder="Any From Site" allLabel="Any From Site"
                />
              </div>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>To Site</label>
                <MultiSelectDropdown
                  options={siteOptions} selected={filters.dest_sites||[]}
                  onChange={v=>setF('dest_sites',v)}
                  placeholder="Any To Site" allLabel="Any To Site"
                />
              </div>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Status</label>
                <MultiSelectDropdown
                  options={TRANSFER_STATUSES} selected={filters.statuses||[]}
                  onChange={v=>setF('statuses',v)}
                  placeholder="All Statuses" allLabel="All Statuses"
                />
              </div>
            </>
          )}

          {/* P2 Transaction Type */}
          {reportId === 'p2-deals' && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>P2 View</label>
              <div style={{ display:'flex',gap:5,flexWrap:'wrap' }}>
                {P2_TXN_TYPES.map(v=>(
                  <button key={v.value} data-testid={`detailed-p2-view-${v.value}`} onClick={()=>setF('p2_txn_type',v.value)} style={{ ...accentBtn(filters.p2_txn_type===v.value), fontSize:10 }}>{v.label}</button>
                ))}
              </div>
            </div>
          )}

          {/* P2 Status (only for deals sub-type) */}
          {reportId === 'p2-deals' && !['receipts','expenses'].includes(filters.p2_txn_type) && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>P2 Status</label>
              <MultiSelectDropdown
                options={P2_STATUSES} selected={filters.statuses||[]}
                onChange={v=>setF('statuses',v)}
                placeholder="All" allLabel="All"
                data-testid="detailed-filter-p2-status"
              />
            </div>
          )}

          {/* Item (inventory-transactions) */}
          {reportId === 'inventory-transactions' && itemOptions.length > 0 && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Item</label>
              <MultiSelectDropdown
                options={itemOptions} selected={filters.item_ids||[]} onSearch={searchItemOptions}
                onChange={v=>setF('item_ids',v)}
                placeholder="All Items" allLabel="All Items"
                data-testid="detailed-filter-item"
              />
            </div>
          )}

          {/* Loan Transaction Type */}
          {reportId === 'loans' && (
            <>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>View</label>
                <div style={{ display:'flex',gap:5,flexWrap:'wrap' }}>
                  {LOAN_TXN_TYPES.map(v=>(
                    <button key={v.value} data-testid={`loan-view-${v.value}`} onClick={()=>setF('loan_txn_type',v.value)} style={{ ...accentBtn(filters.loan_txn_type===v.value), fontSize:10 }}>{v.label}</button>
                  ))}
                </div>
              </div>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Loan Status</label>
                <MultiSelectDropdown options={LOAN_STATUSES} selected={filters.loan_statuses||[]} onChange={v=>setF('loan_statuses',v)} placeholder="All" allLabel="All" />
              </div>
            </>
          )}

          {/* FD/BG Type + Status */}
          {reportId === 'fd-bg' && (
            <>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Instrument Type</label>
                <div style={{ display:'flex',gap:5,flexWrap:'wrap' }}>
                  {FD_BG_TYPES.map(v=>(
                    <button key={v.value} onClick={()=>setF('fd_bg_type',v.value)} style={{ ...accentBtn(filters.fd_bg_type===v.value), fontSize:10 }}>{v.label}</button>
                  ))}
                </div>
              </div>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>
                  {filters.fd_bg_type==='bg' ? 'BG Status' : filters.fd_bg_type==='fd' ? 'FD Status' : 'Status'}
                </label>
                <MultiSelectDropdown
                  options={filters.fd_bg_type==='bg' ? BG_STATUSES : filters.fd_bg_type==='fd' ? FD_STATUSES : [...FD_STATUSES,...BG_STATUSES]}
                  selected={filters.statuses||[]} onChange={v=>setF('statuses',v)}
                  placeholder="All" allLabel="All" />
              </div>
            </>
          )}

          {/* Inventory Transaction Type */}
          {reportId === 'inventory-transactions' && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Transaction Type</label>
              <MultiSelectDropdown
                options={INV_TXN_TYPES} selected={filters.txn_types||[]}
                onChange={v=>setF('txn_types',v)}
                placeholder="All Types" allLabel="All Types"
              />
            </div>
          )}

          {/* Checked Status — all reports that have checked_status */}
          {!['total-expense','other-expenses','roznamcha','salary-payments','other-income','site-transfers','p2-deals','inventory-transactions','loans','fd-bg'].includes(reportId) && (
            <div>
              <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4,fontWeight:700,textTransform:'uppercase',letterSpacing:'0.1em' }}>Verification</label>
              <div style={{ display:'flex',gap:5 }}>
                {['all','checked','unchecked'].map(v=>(
                  <button key={v} onClick={()=>setF('checked',v)} style={{ ...accentBtn(filters.checked===v), textTransform:'capitalize' }}>{v}</button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Advanced toggle */}
        <div>
          <button type="button" onClick={()=>setShowAdvanced(!showAdvanced)}
            style={{ display:'flex',alignItems:'center',gap:6,fontSize:11,color:'#64748b',background:'none',border:'none',cursor:'pointer',padding:0 }}>
            <Filter style={{ width:12,height:12 }}/>
            Advanced Filters
            {showAdvanced ? <ChevronUp style={{ width:12,height:12 }}/> : <ChevronDown style={{ width:12,height:12 }}/>}
          </button>
          {showAdvanced && (
            <div style={{ display:'flex',gap:10,flexWrap:'wrap',marginTop:10,paddingTop:10,borderTop:'1px solid #f1f5f9' }}>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4 }}>Min Amount</label>
                <input type="number" placeholder="0" value={filters.amount_min||''} onChange={e=>setF('amount_min',e.target.value||null)}
                  style={{ width:120,height:34,padding:'0 10px',fontSize:12,border:'1.5px solid #e2e8f0',borderRadius:8,outline:'none' }}/>
              </div>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4 }}>Max Amount</label>
                <input type="number" placeholder="No limit" value={filters.amount_max||''} onChange={e=>setF('amount_max',e.target.value||null)}
                  style={{ width:120,height:34,padding:'0 10px',fontSize:12,border:'1.5px solid #e2e8f0',borderRadius:8,outline:'none' }}/>
              </div>
              <div>
                <label style={{ fontSize:9,color:'#94a3b8',display:'block',marginBottom:4 }}>Keyword / Ref No</label>
                <input placeholder="Search..." value={filters.keyword||''} onChange={e=>setF('keyword',e.target.value)}
                  style={{ width:180,height:34,padding:'0 10px',fontSize:12,border:'1.5px solid #e2e8f0',borderRadius:8,outline:'none' }}/>
              </div>
            </div>
          )}
        </div>

        {/* Apply + Reset */}
        <div style={{ display:'flex',gap:8 }}>
          <button onClick={onApply} data-testid="detailed-filter-apply"
            style={{ display:'flex',alignItems:'center',gap:5,height:34,padding:'0 18px',fontSize:11,fontWeight:700,color:'#fff',borderRadius:8,cursor:'pointer',background:`linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.8))`,border:'none',boxShadow:`0 3px 8px rgba(${pal.shadow},0.25)` }}>
            <Filter style={{ width:12,height:12 }}/>Apply Filters
          </button>
          <button onClick={()=>{ setFilters(defaultFilters()); setTimeout(onApply,50); }} data-testid="detailed-filter-reset"
            style={{ display:'flex',alignItems:'center',gap:5,height:34,padding:'0 14px',fontSize:11,fontWeight:700,color:'#64748b',borderRadius:8,cursor:'pointer',background:'#f1f5f9',border:'none' }}>
            <X style={{ width:12,height:12 }}/>Reset
          </button>
        </div>
      </div>
    </FloatCard>
  );
};

/* ─────────── Default filter state ─────────── */
const defaultFilters = () => {
  const fy = DATE_PRESETS[0].get();
  return { datePreset:'this_fy', date_from:fy.from, date_to:fy.to, site_ids:[], checked:'all',
           bill_types:[], party_ids:[], party_types:[], payment_modes:[], bank_ids:[], challan_status:[],
           expense_types:[], categories:[], staff_ids:[], month:'', income_sources:[],
           source_sites:[], dest_sites:[], statuses:[], item_ids:[], txn_types:[],
           p2_txn_type:'deals', loan_txn_type:'loans', loan_statuses:[], fd_bg_type:'all',
           amount_min:null, amount_max:null, keyword:'' };
};

/* ─────────── Filters → API params mapper ─────────── */
const buildParams = (reportId, filters, page) => {
  const p = { page, limit: 25 };
  if (filters.site_ids?.length)      p.sites       = filters.site_ids.join(',');
  if (filters.date_from)             p.date_from   = filters.date_from;
  if (filters.date_to)               p.date_to     = filters.date_to;
  if (filters.amount_min != null)    p.amount_min  = filters.amount_min;
  if (filters.amount_max != null)    p.amount_max  = filters.amount_max;
  if (filters.keyword)               p.keyword     = filters.keyword;
  if (filters.checked && filters.checked !== 'all') p.checked = filters.checked;

  // Report-specific
  if (['bills','challans'].includes(reportId)) {
    if (filters.bill_types?.length)    p.bill_types   = filters.bill_types.join(',');
    if (filters.party_ids?.length)     p.party_ids    = filters.party_ids.join(',');
    if (filters.challan_status?.length)p.challan_status=filters.challan_status.join(',');
  }
  if (reportId === 'payments') {
    if (filters.party_ids?.length)    p.party_ids     = filters.party_ids.join(',');
    if (filters.party_types?.length)  p.party_types   = filters.party_types.join(',');
    if (filters.payment_modes?.length)p.payment_modes = filters.payment_modes.join(',');
    if (filters.bank_ids?.length)     p.bank_ids      = filters.bank_ids.join(',');
  }
  if (EXPENSE_REPORT_IDS.has(reportId)) { if (filters.expense_types?.length) p.expense_types = filters.expense_types.join(','); }
  if (reportId === 'roznamcha')       { if (filters.categories?.length) p.categories = filters.categories.join(','); }
  if (reportId === 'salary-payments') {
    if (filters.staff_ids?.length)    p.staff_ids     = filters.staff_ids.join(',');
    if (filters.month)                p.month         = filters.month;
    if (filters.payment_modes?.length)p.payment_modes = filters.payment_modes.join(',');
  }
  if (reportId === 'other-income')    { if (filters.income_sources?.length) p.income_sources = filters.income_sources.join(','); }
  if (reportId === 'site-transfers') {
    if (filters.source_sites?.length) p.source_sites  = filters.source_sites.join(',');
    if (filters.dest_sites?.length)   p.dest_sites    = filters.dest_sites.join(',');
    if (!filters.source_sites?.length && !filters.dest_sites?.length && filters.site_ids?.length) p.any_sites = filters.site_ids.join(',');
    if (filters.statuses?.length)     p.statuses      = filters.statuses.join(',');
  }
  if (reportId === 'p2-deals') {
    if (filters.p2_txn_type)          p.txn_type      = filters.p2_txn_type;
    if (filters.party_ids?.length)    p.party_ids     = filters.party_ids.join(',');
    if (filters.statuses?.length)     p.statuses      = filters.statuses.join(',');
  }
  if (reportId === 'loans') {
    p.txn_type = filters.loan_txn_type || 'loans';
    if (filters.loan_statuses?.length)p.statuses = filters.loan_statuses.join(',');
  }
  if (reportId === 'fd-bg') {
    p.instrument_type = filters.fd_bg_type || 'all';
    if (filters.statuses?.length)     p.statuses = filters.statuses.join(',');
  }
  if (reportId === 'inventory-transactions') {
    if (filters.item_ids?.length)     p.item_ids      = filters.item_ids.join(',');
    if (filters.txn_types?.length)    p.txn_types     = filters.txn_types.join(',');
  }
  return p;
};


/* ─────────── MAIN PAGE ─────────── */
const byType = (rows, fallback) => {
  const groups = {};
  rows.forEach(r => { const g = (groups[r[4] || fallback] ||= [r[4] || fallback, 0, 0]); g[1] += 1; g[2] += Number(r[5]) || 0; });
  return Object.values(groups);
};

// Excel / PDF of every record of the report with the filters on screen (all pages, not just this one).
const DetailedExport = ({ rpt, filters, summary, pal }) => {
  const [busy, setBusy] = useState(false);
  const run = async fmt => {
    setBusy(true);
    try {
      const cards = [];
      for (let page = 1, pages = 1; page <= pages && page <= 100; page += 1) {
        const res = await api.get(`/api/detailed-reports${rpt.endpoint}`, { params: { ...buildParams(rpt.id, filters, page), limit: 100 } });
        pages = res.data.pages || 1;
        if (pages > 100) {   // 1F.4 never cut the list silently: more than 10,000 entries is said plainly
          toast.error(`Is export me ${recordCount(res.data) || 'bahut'} entries hain (10,000 se zyada). Tareekh ya site chhoti karke dobara Excel / PDF banaiye.`, { duration: 9000 });
          return;
        }
        cards.push(...(res.data.cards || []));
      }
      const isPay = rpt.id === 'payments';
      const rows = cards.map(c => { const f = cardFacts(c); return [f.refNo, f.date ? formatDate(f.date) : '', f.party, f.site, f.module, typeof f.amount === 'number' ? f.amount : '', c.checked_status || '', ...(isPay ? [f.bank] : [])]; });
      const period = [filters.date_from && formatDate(filters.date_from), filters.date_to && formatDate(filters.date_to)].filter(Boolean).join(' to ');
      const totals = [['Records', rows.length], ...(summary?.total_amount ? [['Total Amount', summary.total_amount]] : []), ...(summary?.by_bank || []).map(b => [`Bank: ${b.bank_account} (${b.count})`, b.amount])];
      await exportSummaryDetail(fmt, { filename: `detailed_${rpt.id}`, title: rpt.name, period,
        summary: { totals, head: ['Type', 'Records', 'Amount'], rows: byType(rows, rpt.name) },
        detail: { head: ['Ref No', 'Date', 'Party', 'Site', 'Type', 'Amount', 'Checking', ...(isPay ? ['Bank'] : [])], rows } });
    } catch (error) { toast.error(error.response?.data?.detail || 'Export failed'); }
    finally { setBusy(false); }
  };
  return (
    <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
      {['excel', 'pdf'].map(fmt => (
        <button key={fmt} type="button" disabled={busy} onClick={() => run(fmt)} data-testid={`detailed-export-${fmt}`}
          style={{ padding: '6px 14px', borderRadius: 8, fontSize: 12, fontWeight: 700, cursor: busy ? 'wait' : 'pointer', background: '#fff', color: pal.accent, border: `1px solid rgba(${pal.shadow},0.3)` }}>
          {busy ? '…' : fmt === 'excel' ? 'Excel' : 'PDF'}
        </button>
      ))}
    </div>
  );
};

const DetailedReportsPage = () => {
  const { sites: allSites } = useSite();
  const { canAccessSite, user } = useAuth();
  const sites = (allSites || []).filter(s => canAccessSite(s.id));
  const [catalog, setCatalog]       = useState(null);
  const [activeRpt, setActiveRpt]   = useState(null);
  const [cards, setCards]           = useState([]);
  const [summary, setSummary]       = useState(null);
  const [sourceReport, setSourceReport] = useState(null);
  const [loading, setLoading]       = useState(false);
  const [pagination, setPagination] = useState({ page:1, total:0, pages:0 });
  const [filters, setFilters]       = useState(defaultFilters);
  const [loadedView, setLoadedView] = useState('deals');

  useEffect(() => {
    api.get('/api/detailed-reports/catalog').then(r=>setCatalog(r.data)).catch(()=>toast.error('Failed to load'));
  }, []);

  const loadCards = useCallback(async (rpt, page=1, flt) => {
    if (!rpt) return;
    setLoading(true); setSourceReport(null);
    try {
      const params = buildParams(rpt.id, flt||filters, page);
      const res = await api.get(`/api/detailed-reports${rpt.endpoint}`, { params });
      setCards(res.data.cards || []);
      setLoadedView(params.txn_type || 'deals');
      setSourceReport(res.data.report_contract === 'source-positions-v165' ? res.data : null);
      setSummary(res.data.summary || null);
      setPagination({ page: res.data.page||1, total: recordCount(res.data), pages: res.data.pages||1 });
    } catch (error) {
      setCards([]); setSummary(null); setSourceReport(null); setPagination({ page: 1, total: 0, pages: 0 });
      toast.error(error.response?.data?.detail || 'Failed to load report');
    }
    finally { setLoading(false); }
  }, [filters]);

  const openReport = (rpt) => {
    const f = defaultFilters();
    setFilters(f);
    setActiveRpt(rpt);
    setCards([]);
    setSummary(null);
    setSourceReport(null);
    setLoadedView('deals');
    // auto-load after state settles
    setTimeout(() => {
      const params = buildParams(rpt.id, f, 1);
      api.get(`/api/detailed-reports${rpt.endpoint}`, { params }).then(res => {
        setCards(res.data.cards||[]);
        setSourceReport(res.data.report_contract === 'source-positions-v165' ? res.data : null);
        setSummary(res.data.summary||null);
        setPagination({ page:res.data.page||1, total:recordCount(res.data), pages:res.data.pages||1 });
      }).catch(()=>toast.error('Failed')).finally(()=>setLoading(false));
    }, 50);
  };

  const handleApply = () => loadCards(activeRpt, 1);
  useOpenParam(catalog, id => { const rpt = (catalog.reports || []).find(r => r.id === id); if (rpt) openReport(rpt); });

  if (!catalog) return (
    <div style={{ display:'flex',justifyContent:'center',padding:'60px 0' }}>
      <Loader2 style={{ width:28,height:28,color:'#0d9488',animation:'spin 1s linear infinite' }}/>
    </div>
  );

  // ── Detail view ──────────────────────────────────────────────────────────
  if (activeRpt) {
    const meta = REPORT_META[activeRpt.id] || REPORT_META.bills;
    const pal  = PALETTE[meta.palIdx] || PALETTE[0];
    const Icon = meta.icon;

    return (
      <ReportShell inset wide={Boolean(sourceReport)} title={activeRpt.name} subtitle={activeRpt.description} palette={pal} breadcrumbs={['Reports', 'Detailed Reports']} icon={Icon}
        onBack={()=>{setActiveRpt(null);setCards([]);setSummary(null);}}
        actions={summary && !sourceReport && [
                  { label:'Count',          val: summary.count?.toLocaleString('en-IN'), show:true },
                  { label:'Total Amount',   val: formatCurrency(summary.total_amount||0), show:(summary.total_amount||0)>0 },
                  { label:'Net',            val: formatCurrency(summary.total_net||0),    show:(summary.total_net||0)>0 },
                  { label:'Commission',     val: formatCurrency(summary.total_commission||0), show:(summary.total_commission||0)>0 },
                  { label:'Pending',        val: formatCurrency(summary.total_pending||0),    show:(summary.total_pending||0)>0 },
                  { label:'Unchecked',      val: summary.unchecked_count, show: summary.unchecked_count > 0 },
                  { label:'Reversed / Refund', val: formatCurrency((summary.reversed_amount||0)+(summary.refund_amount||0)), show: activeRpt.id === 'payments' && ((summary.reversed_amount||0)+(summary.refund_amount||0)) !== 0 },
                  { label:'Payouts',        val: formatCurrency(summary.gross_payouts||0), show: activeRpt.id === 'salary-payments' && (summary.reversals||0) !== 0 },
                  { label:'Reversals',      val: formatCurrency(summary.reversals||0), show: activeRpt.id === 'salary-payments' && (summary.reversals||0) !== 0 },
                  { label:'Site Share',     val: formatCurrency(summary.selected_site_share||0), show: summary.selected_site_share != null },
                ].filter(x=>x.show).map((x,i)=>(
                  <div key={i} style={{ padding:'6px 12px',background:'rgba(255,255,255,0.6)',borderRadius:10,border:`1px solid rgba(${pal.shadow},0.15)` }} data-testid={`detailed-summary-${x.label.toLowerCase().replace(/\s+/g,'-')}`}>
                    <p style={{ fontSize:8,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',margin:'0 0 1px',fontWeight:700 }}>{x.label}</p>
                    <p style={{ fontSize:14,fontWeight:900,color:pal.accent,margin:0 }}>{x.val}</p>
                  </div>
                ))}>

        {/* One filter panel: Period, Site, Party and report-specific options */}
        <FilterPanel reportId={activeRpt.id} sites={sites} filters={filters} setFilters={setFilters} onApply={handleApply} pal={pal}/>
        {activeRpt.id === 'payments' && summary?.by_bank?.length > 0 && <BankTotals rows={summary.by_bank} pal={pal} />}

        {/* Cards */}
        {!sourceReport && cards.length > 0 && canPermission(user, 'reports.export.export') && <DetailedExport rpt={activeRpt} filters={filters} summary={summary} pal={pal} />}
        <SectionLabel text={`${activeRpt.name}${activeRpt.id === 'p2-deals' ? ` · ${P2_TXN_TYPES.find(v => v.value === loadedView)?.label || 'Deals'}` : ''} — ${pagination.total} ${pagination.total === 1 ? 'Record' : 'Records'}`}/>
        {loading ? (
          <div style={{ display:'flex',justifyContent:'center',padding:'48px 0' }}>
            <Loader2 style={{ width:28,height:28,color:pal.accent,animation:'spin 1s linear infinite' }}/>
          </div>
        ) : sourceReport ? (registerView(sourceReport) ? <SectionReportView key={JSON.stringify(sourceReport.period) + activeRpt.id} view={registerView(sourceReport)} data={sourceReport} prefix="detailed" recent="detailed_reports" />
          : <SourcePositionReport data={sourceReport} showExport />) : cards.length === 0 ? (
          <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
            <div style={{ textAlign:'center',padding:'48px 20px' }}>
              <Icon style={{ width:36,height:36,color:pal.accent,margin:'0 auto 10px',opacity:0.3 }}/>
              <p style={{ fontSize:13,color:'#94a3b8' }}>No transactions found</p>
            </div>
          </FloatCard>
        ) : (
          <div style={{ display:'flex',flexDirection:'column',gap:10 }}>
            {cards.map((card,i)=><TxnCard key={card.id||i} card={card} reportId={activeRpt.id}/>)}
          </div>
        )}

        {/* Pagination */}
        {!sourceReport && pagination.pages > 1 && (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
            <div style={{ padding:'12px 16px',display:'flex',alignItems:'center',justifyContent:'space-between' }}>
              <button disabled={pagination.page<=1} onClick={()=>loadCards(activeRpt, pagination.page-1)}
                style={{ padding:'6px 14px',borderRadius:8,fontSize:11,fontWeight:700,cursor:'pointer',background:pagination.page<=1?'#f1f5f9':'rgba(13,148,136,0.08)',color:pagination.page<=1?'#94a3b8':'#0d9488',border:'none' }}>← Prev</button>
              <span style={{ fontSize:11,fontWeight:700,color:'#475569' }}>Page {pagination.page}/{pagination.pages} · {pagination.total} total</span>
              <button disabled={pagination.page>=pagination.pages} onClick={()=>loadCards(activeRpt, pagination.page+1)}
                style={{ padding:'6px 14px',borderRadius:8,fontSize:11,fontWeight:700,cursor:'pointer',background:pagination.page>=pagination.pages?'#f1f5f9':'rgba(13,148,136,0.08)',color:pagination.page>=pagination.pages?'#94a3b8':'#0d9488',border:'none' }}>Next →</button>
            </div>
          </FloatCard>
        )}
      </ReportShell>
    );
  }

  // ── Catalog view ──────────────────────────────────────────────────────────
  const groups = {};
  (catalog.reports||[]).forEach(r => { const g=r.group||'Other'; if(!groups[g])groups[g]=[]; groups[g].push(r); });

  return (
    <ReportShell inset title="Detailed Reports" palette={PALETTE[5]} breadcrumbs={['Reports', 'Detailed Reports']} icon={FileText} data-testid="detailed-reports-home">
      <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
        <div style={{ padding:'18px 20px',display:'flex',alignItems:'center',gap:14 }}>
          <div style={{ width:44,height:44,borderRadius:12,background:'linear-gradient(135deg,#14b8a6,#0891b2)',display:'flex',alignItems:'center',justifyContent:'center',boxShadow:'0 4px 14px rgba(20,184,166,0.35)' }}>
            <FileText style={{ width:20,height:20,color:'#fff' }}/>
          </div>
          <div>
            <h1 style={{ fontSize:20,fontWeight:900,color:'#0f172a',margin:0,letterSpacing:'-0.02em' }}>Detailed Transaction Reports</h1>
            <p style={{ fontSize:10,color:'#94a3b8',margin:'3px 0 0' }}>
              Every field of every ERP module · {catalog.reports?.length} report types · Multi-select filters · This FY default
            </p>
          </div>
        </div>
      </FloatCard>

      {Object.entries(groups).map(([gname, reports]) => (
        <div key={gname}>
          <SectionLabel text={gname}/>
          <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(220px,1fr))',gap:14 }}>
            {reports.map(rpt => {
              const meta = REPORT_META[rpt.id] || REPORT_META.bills;
              const pal  = PALETTE[meta.palIdx] || PALETTE[0];
              const Icon = meta.icon;
              return (
                <FloatCard key={rpt.id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow}
                  onClick={()=>openReport(rpt)} data-testid={`detailed-card-${rpt.id}`}>
                  <div style={{ padding:'16px' }}>
                    <div style={{ display:'flex',alignItems:'flex-start',justifyContent:'space-between',marginBottom:12 }}>
                      <div style={{ width:36,height:36,borderRadius:10,background:`linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`,display:'flex',alignItems:'center',justifyContent:'center',boxShadow:`0 3px 8px rgba(${pal.shadow},0.22)` }}>
                        <Icon style={{ width:16,height:16,color:'#fff' }}/>
                      </div>
                      <ChevronRight style={{ width:14,height:14,color:pal.accent }}/>
                    </div>
                    <p style={{ fontSize:13,fontWeight:900,color:'#0f172a',margin:'0 0 4px' }}>{rpt.name}</p>
                    <p style={{ fontSize:10,color:'#94a3b8',margin:0,lineHeight:1.5 }}>{rpt.description}</p>
                  </div>
                </FloatCard>
              );
            })}
          </div>
        </div>
      ))}
    </ReportShell>
  );
};

export default DetailedReportsPage;
