import React, { useState, useEffect, useRef, useMemo, useDeferredValue, memo } from 'react';
import { ChallanRefsTable } from '../components/entry/ChallanNumbers';
import { useAuth } from '../context/AuthContext';
import { checkingAPI, formatCurrency, formatDate, formatRate } from '../services/api';
import { useNavigate } from 'react-router-dom';
import axios from '../services/managedAxios';
import { RejectedStrip } from '../components/RejectedBadge';
import { EntryFields } from '../components/checking/EntryFields';
import { PayeeBank } from '../components/checking/PayeeBank';
import { ScBillFacts } from '../components/labour/subcontract/ScBillFacts';
import { EntryChanges } from '../components/checking/EntryChanges';
import { ReceiptCheckDetail } from '../components/checking/ReceiptCheckDetail';
import { CheckCircle, XCircle, AlertCircle, FileText, Receipt, CreditCard, Wallet, Clock, Filter, Timer, Search, Building2, MapPin, User, ChevronDown, Loader2, ShieldCheck, Flag, Edit3, FolderOpen, ArrowUpDown } from 'lucide-react';
import { TdsPartsCard } from '../components/payments/TdsPartsCard';
import { TdsChip, hasTds, kindOf, rupees } from '../components/payments/TdsChip';
import { Button } from '../components/ui/button';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogTitle } from '../components/ui/dialog';
import { toast } from 'sonner';
import { useSite } from '../context/SiteContext';
import { Input } from '../components/ui/input';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard } from '../components/Theme.jsx';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { PHOTO_MODULES } from '../services/documentPipeline';
import { DriveFilePeek } from '../components/drive/DriveFilePeek';
import { isMyEntry, MAKER_NOTE, FIRST_NOTE, isFirstChecker } from '../services/makerChecker';
import { FirstOpinion } from '../components/checking/FirstOpinion';
import { LateTag } from '../components/checking/LateTag';
import { billSourceUrl } from '../components/trips/BillSourceCard';
import { taxPeriodLabel } from '../components/tax/taxPeriod';
import { SlipLines } from '../components/salary/SlipLines';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

const MIN_REVIEW_SECONDS = 30;

// ── Module config ─────────────────────────────────────────────────────────
const MODULE_CFG = {
  bills:        { icon: Receipt,   label: 'Bill',        color: '#e11d48', bg: 'rgba(225,29,72,0.08)',   accentBg: '#fff1f2' },
  challans:     { icon: FileText,  label: 'Challan',     color: '#0284c7', bg: 'rgba(2,132,199,0.08)',    accentBg: '#f0f9ff' },
  payments:     { icon: CreditCard,label: 'Payment',     color: '#059669', bg: 'rgba(5,150,105,0.08)',    accentBg: '#f0fdf4' },
  expenses:     { icon: Wallet,    label: 'Expense',     color: '#d97706', bg: 'rgba(217,119,6,0.08)',    accentBg: '#fffbeb' },
  govt_receipts:{ icon: ShieldCheck,label:'Receipt',     color: '#7c3aed', bg: 'rgba(124,58,237,0.08)',   accentBg: '#faf5ff' },
  uploaded_files:{ icon: FolderOpen, label:'Drive file',  color: '#b45309', bg: 'rgba(180,83,9,0.08)',     accentBg: '#fffbeb' },
  roznamcha_expenses:{ icon: Wallet, label:'Wallet kharch', color: '#0d9488', bg: 'rgba(13,148,136,0.08)', accentBg: '#f0fdfa' },
};
const getModuleCfg = (m) => MODULE_CFG[m] || { icon: Clock, label: m, color: '#64748b', bg: 'rgba(100,116,139,0.08)', accentBg: '#f8fafc' };

// ── Detail renderer per module (Issue 3) ─────────────────────────────────
const BillDetail = ({ detail }) => (
  <div className="space-y-4">
    {/* Line items */}
    {detail.line_items?.length > 0 && (
      <div>
        <p style={{ fontSize:11,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',marginBottom:8 }}>Items</p>
        <div style={{ overflowX:'auto' }}>
          <table style={{ width:'100%',borderCollapse:'collapse',fontSize:12 }}>
            <thead>
              <tr style={{ background:'rgba(225,29,72,0.04)' }}>
                {['Item','Unit','Qty','Rate','Amount'].map((h,i)=>(
                  <th key={i} style={{ padding:'7px 10px',fontSize:9,fontWeight:800,color:'#e11d48',textTransform:'uppercase',letterSpacing:'0.1em',textAlign:i>=2?'right':'left',borderBottom:'1.5px solid rgba(225,29,72,0.1)' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {detail.line_items.map((item,i)=>(
                <tr key={i} style={{ borderBottom:'1px solid #f1f5f9' }}>
                  <td style={{ padding:'8px 10px',fontWeight:600,color:'#0f172a' }}>{item.item_name}</td>
                  <td style={{ padding:'8px 10px',color:'#64748b' }}>{item.unit||'-'}</td>
                  <td style={{ padding:'8px 10px',textAlign:'right',color:'#0f172a' }}>{item.quantity}</td>
                  <td style={{ padding:'8px 10px',textAlign:'right',color:'#0f172a' }} data-testid={`popup-line-rate-${i}`}>{formatRate(item.rate)}</td>
                  <td style={{ padding:'8px 10px',textAlign:'right',fontWeight:700,color:'#0f172a' }}>{formatCurrency(item.amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {/* Totals */}
        <div style={{ borderTop:'2px solid rgba(225,29,72,0.1)',paddingTop:10,marginTop:4 }}>
          <div style={{ display:'flex',flexDirection:'column',gap:4,alignItems:'flex-end' }}>
            {detail.subtotal>0 && <div style={{ display:'flex',gap:24,fontSize:12 }}><span style={{ color:'#64748b' }}>Subtotal</span><span style={{ fontWeight:600 }}>{formatCurrency(detail.subtotal)}</span></div>}
            {detail.discount_amount>0 && <div style={{ display:'flex',gap:24,fontSize:12 }}><span style={{ color:'#64748b' }}>Discount</span><span style={{ fontWeight:600,color:'#e11d48' }}>-{formatCurrency(detail.discount_amount)}</span></div>}
            {detail.transport_charge>0 && <div style={{ display:'flex',gap:24,fontSize:12 }}><span style={{ color:'#64748b' }}>Transport</span><span style={{ fontWeight:600 }}>+{formatCurrency(detail.transport_charge)}</span></div>}
            {detail.gst_amount>0 && <div style={{ display:'flex',gap:24,fontSize:12 }}><span style={{ color:'#64748b' }}>GST {detail.gst_percent?`(${detail.gst_percent}%)`:''}  </span><span style={{ fontWeight:600 }}>+{formatCurrency(detail.gst_amount)}</span></div>}
            <div style={{ display:'flex',gap:24,fontSize:15,fontWeight:900,color:'#e11d48',borderTop:'1px solid rgba(225,29,72,0.15)',paddingTop:6,marginTop:2 }}>
              <span>Grand Total</span><span>{formatCurrency(detail.grand_total||detail.total_amount)}</span>
            </div>
          </div>
        </div>
      </div>
    )}
  </div>
);

const SMALL = { fontSize:11,color:'#64748b',margin:'2px 0 0',overflowWrap:'anywhere' };
const paidFrom = d => (d.is_cash ? ['Cash', d.cash_wallet_name || d.wallet_name] : [d.bank_name || 'Bank', d.bank_account_last4 && `a/c ••${d.bank_account_last4}`]).filter(Boolean).join(d.is_cash ? ' — ' : ' · ');

const PaymentDetail = ({ detail }) => (
  <div className="space-y-3">
    <TdsPartsCard payment={detail} />
    <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:12 }}>
      <div style={{ padding:'12px',background:'rgba(5,150,105,0.05)',borderRadius:10,border:'1px solid rgba(5,150,105,0.1)' }}>
        <p style={{ fontSize:10,fontWeight:700,color:'#94a3b8',margin:'0 0 3px',textTransform:'uppercase' }}>{hasTds(detail) ? 'Total credited to party' : 'Amount Paid'}</p>
        <p style={{ fontSize:20,fontWeight:900,color:'#059669',margin:0 }}>{formatCurrency(detail.amount)}</p>
      </div>
      <div style={{ padding:'12px',background:'rgba(5,150,105,0.05)',borderRadius:10,border:'1px solid rgba(5,150,105,0.1)' }}>
        <p style={{ fontSize:10,fontWeight:700,color:'#94a3b8',margin:'0 0 3px',textTransform:'uppercase' }}>Kis bank se</p>
        <p style={{ fontSize:14,fontWeight:700,color:'#059669',margin:0,overflowWrap:'anywhere' }} data-testid="checking-payment-paid-from">{paidFrom(detail)}</p>
        <p style={SMALL} data-testid="checking-payment-date">Date: {formatDate(detail.payment_date)}</p>
        {detail.reference_no && <p style={SMALL} data-testid="checking-payment-utr">{detail.tax_period ? 'Challan / UTR' : 'UTR / Ref'}: {detail.reference_no}</p>}{detail.cheque_no && <p style={SMALL} data-testid="checking-payment-cheque">Cheque: {detail.cheque_no}</p>}
        {detail.tax_period && <p style={{ ...SMALL, fontWeight: 700 }} data-testid="checking-payment-tax-period">Tax period: {taxPeriodLabel(detail)}</p>}
      </div>
    </div>
    <PayeeBank bank={detail.payee_bank} />
    {detail.bill_references?.length > 0 && <div>
      <p style={{ fontSize:11,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',marginBottom:6 }}>Against Bills</p>
      {detail.bill_references.map((br,i)=>(<div key={i} style={{ display:'flex',justifyContent:'space-between',padding:'6px 10px',background:'rgba(5,150,105,0.04)',borderRadius:8,marginBottom:4 }}>
        <span style={{ fontSize:12,fontWeight:600,color:'#0f172a' }}>{br.bill_no||br.bill_id}</span><span style={{ fontSize:12,fontWeight:700,color:'#059669' }}>{formatCurrency(br.amount)}</span></div>))}
    </div>}
  </div>
);

const GenericDetail = ({ detail }) => (
  <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:10 }}>
    {Object.entries({
      'Amount': formatCurrency(detail.amount||detail.total_amount||detail.net_amount||0),
      'Description': detail.description||detail.category||'-',
      'Remarks': detail.remarks||'-',
    }).map(([k,v])=>(
      <div key={k} style={{ padding:'10px',background:'#f8fafc',borderRadius:8 }}>
        <p style={{ fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 2px',textTransform:'uppercase' }}>{k}</p>
        <p style={{ fontSize:12,fontWeight:600,color:'#0f172a',margin:0 }}>{v}</p>
      </div>
    ))}
  </div>
);

// ── Verify Popup — instant header, skeleton loading for detail ────────────
export const VerifyPopup = ({ entry, onClose, onVerified, pageSessionId }) => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [detail, setDetail]           = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(true);
  const [secondsLeft, setSecondsLeft] = useState(null); // null = waiting for /open
  const [comment, setComment]         = useState('');
  const [verifying, setVerifying]     = useState(false);
  const [actionMode, setActionMode]   = useState(null);
  const [confirmed, setConfirmed]     = useState(false); // checkbox: "I confirm..."
  const timerRef   = useRef(null);
  const startedRef = useRef(false);
  const requestIdRef = useRef(crypto.randomUUID ? crypto.randomUUID() : `req-${Date.now()}-${Math.random().toString(36).slice(2,8)}`);
  const cfg    = { ...getModuleCfg(entry._module), ...(entry._label ? { label: entry._label } : {}) };
  const Icon   = cfg.icon;
  const entryNo = entry._ref||entry.challan_no||entry.bill_no||entry.payment_no||entry.expense_no||entry.receipt_no||'-';
  const amount  = entry._generic ? entry._amount : entry.grand_total||entry.total_amount||entry.amount||entry.net_amount||entry.net_salary||detail?.net_salary||0;

  // Edit routes
  const editRoutes = { bills:`/bills/${entry.id}/edit`, challans:`/challans/${entry.id}/edit`, payments:`/payments/${entry.id}/edit`, expenses:`/expenses/${entry.id}/edit`, pc_entries:`/pc/${entry.id}/edit`, labour_register:`/labour-register?open=${entry.id}`, trip_register:`/trip-register?open=${entry.id}`, kiraya_register:`/kiraya-register?open=${entry.id}` };
  const editUrl = (entry._module === 'bills' && billSourceUrl(entry)) || editRoutes[entry._module];

  // On mount: parallel — (1) call /open for timer, (2) fetch detail
  useEffect(() => {
    let mounted = true;

    // (1) /open — get remaining seconds, pass page_session_id. Detail loads after it: /open is a save, and a read that overlaps a save is retried.
    checkingAPI.openEntry(entry._module, entry.id, { page_session_id: pageSessionId })
      .then(r => { if (mounted) setSecondsLeft(r.data?.remaining_seconds ?? 0); })
      .catch(() => { if (mounted) { setSecondsLeft(null); toast.error('Review session could not start. Reopen the receipt to retry.'); } })
      .finally(() => { if (mounted) loadDetail(); });

    // (2) detail fetch
    const modMap = { bills:'bills', challans:'challans', payments:'payments', expenses:'expenses', govt_receipts:'govt-receipts', salary_slips:'salary_slips', staff_advances:'staff_advances' };
    const detailKey = { bills:'bill', challans:'challan', payments:'payment', expenses:'expense', govt_receipts:'receipt', salary_slips:'slip' };
    const mod = modMap[entry._module];
    const loadDetail = () => {
    if (entry._generic || mod) {   // R-BUG-478: a detail that does not load keeps Verify / Reject locked (nothing is checked unseen)
      api.get(`/api/checking/${entry._module}/${entry.id}/detail`)
        .then(r => { if (mounted) setDetail(entry._generic ? (r.data || {}) : (r.data?.[detailKey[entry._module]] || r.data?.bill || r.data?.challan || r.data?.payment || r.data?.expense || r.data?.receipt || r.data || {})); })
        .catch(() => { if (mounted) { setDetail({ _failed: true }); toast.error('Entry ki detail load nahi hui. Band karke dobara kholo.'); } })
        .finally(() => { if (mounted) setLoadingDetail(false); });
    } else { setLoadingDetail(false); }
    };

    return () => { mounted = false; clearInterval(timerRef.current); };
  }, []); // eslint-disable-line

  // Each tick owns its timeout; state updates must not cancel a one-shot interval.
  useEffect(() => {
    if (secondsLeft === null || secondsLeft <= 0) return;
    const timer = setTimeout(() => setSecondsLeft(s => s === null ? null : Math.max(0, s - 1)), 1000);
    return () => clearTimeout(timer);
  }, [secondsLeft]);

  const handleAction = async (status) => {
    const sl = secondsLeft ?? 0;
    if ((status === 'checked' || status === 'rejected') && sl > 0) {
      toast.error(`${sl} seconds remaining`); return;
    }
    if ((status === 'checked' || status === 'rejected') && !confirmed) {
      toast.error('Please confirm the checkbox first'); return;
    }
    if ((status === 'rejected' || status === 'flagged') && !comment.trim()) {
      toast.error('Please add a reason'); return;
    }
    setVerifying(true);
    try {
      const res = await checkingAPI.verifyEntry(entry._module, entry.id, {
        checked_status: status,
        comment: comment || null,
        checkbox_confirmed: confirmed,
        request_id: requestIdRef.current
      });
      const msgs = { checked:'Entry verified', rejected:'Entry rejected', flagged:'Sent for 2nd opinion' };
      toast.success(res?.data?.message || msgs[status]);
      onVerified();
    } catch (e) {
      const msg = e?.response?.data?.detail || 'Failed';
      if (e?.response?.status === 429) {
        const match = msg.match(/(\d+) seconds/);
        if (match) { startedRef.current = false; setSecondsLeft(parseInt(match[1])); }
      }
      toast.error(msg);
    } finally { setVerifying(false); }
  };

  const mine        = isMyEntry(entry, user);
  const blockedMaker = mine || isMyEntry(detail, user);
  // 2nd Opinion: the first checker's facts come with the list row; a report row or receipt page may only have them in the detail.
  const waiting    = (detail?.entry?.checked_status || detail?.checked_status || entry.checked_status) === 'flagged';
  const first      = { ...entry, checked_status: waiting ? 'flagged' : entry.checked_status, flagged_by: entry.flagged_by || detail?.entry?.flagged_by || detail?.flagged_by,
    flagged_by_name: entry.flagged_by_name || detail?.entry?.flagged_by_name || detail?.flagged_by_name, flag_kind: entry.flag_kind || detail?.entry?.flag_kind || detail?.flag_kind,
    flagged_at: entry.flagged_at || detail?.entry?.flagged_at || detail?.flagged_at, flag_reason: entry.flag_reason || detail?.entry?.flag_reason || detail?.flag_reason };
  const firstMine  = !blockedMaker && isFirstChecker(first, user);
  const blocked    = blockedMaker || firstMine;
  const sl         = secondsLeft ?? MIN_REVIEW_SECONDS;
  const canVerify  = secondsLeft !== null && secondsLeft === 0 && !loadingDetail && !detail?._failed;
  const progressPct = secondsLeft === null ? 0 : Math.round(((MIN_REVIEW_SECONDS - sl) / MIN_REVIEW_SECONDS) * 100);

  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent data-testid="verify-modal" style={{ maxWidth:660, padding:0, overflow:'hidden', borderRadius:20, border:'none', gridTemplateColumns:'minmax(0, 1fr)' }}>
        <DialogTitle style={{ position:'absolute', width:1, height:1, overflow:'hidden', clip:'rect(0,0,0,0)', whiteSpace:'nowrap' }}>
          Verify {cfg.label}: {entryNo}
        </DialogTitle>

        {/* ── HEADER — shows INSTANTLY from props, no API needed ── */}
        <div style={{ background:cfg.accentBg, padding:'16px 20px', borderBottom:`2px solid ${cfg.color}22` }}>
          <div style={{ display:'flex',alignItems:'center',gap:11,marginBottom:3,paddingRight:64 }}>
            <div style={{ width:38,height:38,borderRadius:11,background:cfg.bg,display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
              <Icon style={{ width:18,height:18,color:cfg.color }} />
            </div>
            <div style={{ flex:1,minWidth:0 }}>
              <div style={{ display:'flex',alignItems:'center',gap:7,flexWrap:'wrap' }}>
                <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:cfg.bg,color:cfg.color,textTransform:'uppercase' }}>{cfg.label}</span>
                <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:'rgba(245,158,11,0.1)',color:'#d97706',textTransform:'uppercase' }}>
                  {waiting ? '2nd Opinion' : 'Pending Verification'}
                </span><LateTag entry={entry} testId="popup-late-tag" />
              </div>
              <h2 style={{ fontSize:17,fontWeight:900,color:'#0f172a',margin:'2px 0 0' }} data-testid="popup-entry-no">{entryNo}</h2>
            </div>
            <div style={{ textAlign:'right',flexShrink:0 }}>
              <p style={{ fontSize:9,fontWeight:700,color:'#94a3b8',margin:0 }}>Total</p>
              <p style={{ fontSize:20,fontWeight:900,color:cfg.color,margin:0,letterSpacing:'-0.03em' }}>{formatCurrency(amount)}</p>
            </div>
          </div>
          <div style={{ display:'flex',gap:12,flexWrap:'wrap' }}>
            {entry.site_name  && <div style={{ display:'flex',alignItems:'center',gap:3,fontSize:11,color:'#64748b' }}><MapPin style={{width:10,height:10}}/>{entry.site_name}</div>}
            {entry.party_name && <div style={{ display:'flex',alignItems:'center',gap:3,fontSize:11,color:'#64748b' }}><User style={{width:10,height:10}}/>{entry.party_name}</div>}
            {entry.operator_name && <div style={{ display:'flex',alignItems:'center',gap:3,fontSize:11,color:'#64748b' }}><Building2 style={{width:10,height:10}}/>By: {entry.operator_name}</div>}
            <div style={{ display:'flex',alignItems:'center',gap:3,fontSize:11,color:'#64748b' }}><Clock style={{width:10,height:10}}/>{formatDate(entry.created_at)}</div>
          </div>
          {waiting ? <FirstOpinion entry={first} testId="popup-first-opinion" /> : entry.flag_reason && (
            <div style={{ marginTop:7,padding:'6px 10px',background:'rgba(245,158,11,0.08)',borderRadius:8,borderLeft:'3px solid #f59e0b',display:'flex',gap:5 }}>
              <Flag style={{ width:10,height:10,color:'#d97706',flexShrink:0,marginTop:2 }} />
              <p style={{ fontSize:11,fontWeight:600,color:'#92400e',margin:0 }}>{entry.flag_reason}</p>
            </div>
          )}
        </div>

        {/* ── BODY — skeleton while loading, rich detail after ── */}
        <div style={{ padding:'16px 20px', maxHeight:290, overflowY:'auto' }}>
          {loadingDetail ? (
            /* Skeleton rows — feels faster than a spinner */
            <div style={{ display:'flex',flexDirection:'column',gap:8 }}>
              <div style={{ height:11,background:'linear-gradient(90deg,#f1f5f9 25%,#e2e8f0 50%,#f1f5f9 75%)',borderRadius:6,width:'60%',animation:'shimmer 1.5s infinite' }} />
              <div style={{ height:36,background:'#f8fafc',borderRadius:8,border:'1px solid #f1f5f9',padding:'8px 10px',display:'flex',gap:12 }}>
                {['40%','15%','10%','15%','18%'].map((w,i)=>(
                  <div key={i} style={{ height:'100%',background:'#e2e8f0',borderRadius:4,width:w,animation:'shimmer 1.5s infinite',animationDelay:`${i*0.1}s` }} />
                ))}
              </div>
              {[1,2].map(i=>(
                <div key={i} style={{ height:36,background:'#fff',borderRadius:8,border:'1px solid #f1f5f9',padding:'8px 10px',display:'flex',gap:12 }}>
                  {['40%','15%','10%','15%','18%'].map((w,j)=>(
                    <div key={j} style={{ height:'100%',background:'#f1f5f9',borderRadius:4,width:w,animation:'shimmer 1.5s infinite',animationDelay:`${(i+j)*0.08}s` }} />
                  ))}
                </div>
              ))}
            </div>
          ) : (
            <div className="space-y-4">
              {detail?._failed && <p data-testid="popup-detail-failed" style={{ fontSize:12,fontWeight:600,color:'#b91c1c',margin:0 }}>Entry ki detail load nahi hui, isliye Verify / Reject band hai. Popup band karke dobara kholo.</p>}
              {entry._module==='challans' && detail && <ChallanRefsTable testId="popup-challan-numbers" refs={[{ company_challan_no: detail.company_challan_no, system_challan_no: detail.challan_no, vehicle_no: detail.vehicle_no }]} />}
              {entry._module==='bills' && detail?.challan_refs?.length > 0 && <ChallanRefsTable testId="popup-challan-numbers" refs={detail.challan_refs} />}
              {(entry._module==='bills'||entry._module==='challans') && detail && <BillDetail detail={detail} />}
              {entry._module==='bills' && detail?.subcontract_bill && <ScBillFacts bill={detail} showLink={false} />}
              {entry._module==='payments' && detail && <PaymentDetail detail={detail} />}
              {entry._module === 'uploaded_files' && <DriveFilePeek file={entry} />}
              {(entry._generic || entry._module === 'staff_advances') && detail && <EntryFields detail={detail} />}
              {entry._module==='govt_receipts' && detail?.id && <ReceiptCheckDetail detail={detail} />}
              {entry._module==='salary_slips' && detail?.id && <div data-testid="popup-salary-slip"><p className="mb-2 text-xs font-semibold text-slate-700">{detail.staff_name} · {detail.month}{detail.haazri ? ` · Haazri ${detail.haazri.p} P + ${detail.haazri.h} Aadha = ${detail.haazri.days} din` : ''}</p><SlipLines slip={detail} prefix="popup-" /></div>}
              {!entry._generic && !['bills','challans','payments','govt_receipts','salary_slips','staff_advances'].includes(entry._module) && detail && <GenericDetail detail={detail} />}
              {entry._module !== 'uploaded_files' && <EntryChanges module={entry._module} entryId={entry.id} />}
              {PHOTO_MODULES.includes(entry._module) && <div data-testid="popup-entry-photos"><EntryDocuments module={entry._module} entityId={entry.id} compact title="Photos" /></div>}
              {(entry.remarks||detail?.remarks) && (
                <div style={{ padding:'8px 10px',background:'#f8fafc',borderRadius:9,borderLeft:'3px solid #cbd5e1' }}>
                  <p style={{ fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 2px',textTransform:'uppercase' }}>Remarks</p>
                  <p style={{ fontSize:12,color:'#475569',margin:0 }}>{entry.remarks||detail?.remarks}</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* ── FOOTER: Timer + Checkbox + Actions ── */}
        <div style={{ padding:'12px 20px', background:'#f8fafc', borderTop:'1px solid #e2e8f0' }}>
          {/* Timer */}
          {secondsLeft === null ? (
            <div style={{ height:32,marginBottom:10,display:'flex',alignItems:'center',gap:6,color:'#94a3b8',fontSize:11 }}>
              <Loader2 style={{width:12,height:12,animation:'spin 1s linear infinite'}}/> Connecting...
            </div>
          ) : sl > 0 ? (
            <div style={{ marginBottom:10 }}>
              <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:4 }}>
                <div style={{ display:'flex',alignItems:'center',gap:5,fontSize:11,fontWeight:700,color:'#d97706' }}>
                  <Timer style={{width:12,height:12}}/>{sl}s remaining — review carefully
                </div>
                <span style={{ fontSize:10,color:'#94a3b8' }}>{progressPct}%</span>
              </div>
              <div style={{ height:4,background:'#e2e8f0',borderRadius:3,overflow:'hidden' }}>
                <div style={{ height:'100%',width:`${progressPct}%`,background:'linear-gradient(90deg,#f97316,#eab308)',borderRadius:3,transition:'width 1s linear' }}/>
              </div>
            </div>
          ) : (
            <div style={{ display:'flex',alignItems:'center',gap:5,marginBottom:10,padding:'6px 10px',background:'rgba(5,150,105,0.08)',borderRadius:7 }}>
              <CheckCircle style={{width:12,height:12,color:'#059669'}}/><span style={{ fontSize:11,fontWeight:700,color:'#059669' }}>Review complete — actions unlocked</span>
            </div>
          )}

          {blockedMaker && (
            <div data-testid="maker-checker-banner" style={{ display:'flex',alignItems:'flex-start',gap:8,marginBottom:10,padding:'8px 10px',background:'rgba(79,70,229,0.07)',border:'1.5px solid rgba(79,70,229,0.2)',borderRadius:8 }}>
              <ShieldCheck style={{ width:14,height:14,color:'#4f46e5',flexShrink:0,marginTop:1 }} />
              <span style={{ fontSize:12,fontWeight:600,color:'#3730a3',lineHeight:1.4 }}>Yeh entry aapne banayi ya badli hai. Apni entry khud check nahi hoti — koi doosra check karega.</span>
            </div>
          )}
          {firstMine && (
            <div data-testid="first-checker-banner" style={{ display:'flex',alignItems:'flex-start',gap:8,marginBottom:10,padding:'8px 10px',background:'rgba(245,158,11,0.08)',border:'1.5px solid rgba(245,158,11,0.3)',borderRadius:8 }}>
              <ShieldCheck style={{ width:14,height:14,color:'#d97706',flexShrink:0,marginTop:1 }} />
              <span style={{ fontSize:12,fontWeight:600,color:'#92400e',lineHeight:1.4 }}>{FIRST_NOTE}</span>
            </div>
          )}
          {/* Confirmation checkbox — must tick before verify/reject */}
          {canVerify && !blocked && (
            <label data-testid="confirm-checkbox-label"
              style={{ display:'flex',alignItems:'flex-start',gap:8,marginBottom:10,padding:'8px 10px',
                background: confirmed ? 'rgba(5,150,105,0.06)' : 'rgba(100,116,139,0.04)',
                borderRadius:8, border: confirmed ? '1.5px solid rgba(5,150,105,0.2)' : '1.5px solid #e2e8f0',
                cursor:'pointer', transition:'all 0.15s' }}>
              <input type="checkbox" checked={confirmed} onChange={e => setConfirmed(e.target.checked)}
                data-testid="confirm-checkbox"
                style={{ marginTop:2, accentColor:'#059669', width:16, height:16, cursor:'pointer' }} />
              <span style={{ fontSize:12, fontWeight:600, color: confirmed ? '#059669' : '#64748b', lineHeight:1.4 }}>
                I confirm this entry matches the physical records and is accurate for verification
              </span>
            </label>
          )}

          {!blocked && (actionMode || canVerify) && (
            <Textarea value={comment} onChange={e => setComment(e.target.value)}
              placeholder={actionMode==='reject'?(waiting?'Final rejection reason (required)...':'Rejection reason (required) — goes to 2nd opinion...'):actionMode==='flag'?'Flag reason (required)...':'Verification note (optional)...'}
              rows={2} className="mb-2" data-testid="verify-comment" style={{ fontSize:12 }} />
          )}

          <div style={{ display:'flex',gap:7 }}>
            <button onClick={onClose} style={{ flex:'0 0 auto',height:36,padding:'0 14px',borderRadius:8,border:'1.5px solid #e2e8f0',background:'#fff',fontSize:12,fontWeight:600,color:'#64748b',cursor:'pointer' }}>Close</button>
            {editUrl && (
              <button onClick={() => { onClose(); navigate(editUrl); }} data-testid="edit-btn"
                style={{ flex:'1 1 auto',height:36,padding:'0 12px',borderRadius:8,border:'1.5px solid rgba(79,70,229,0.3)',background:'rgba(79,70,229,0.06)',fontSize:12,fontWeight:700,color:'#4f46e5',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center',gap:4 }}>
                <Edit3 style={{width:12,height:12}}/>Edit
              </button>
            )}
            {!blocked && <>
            {!waiting && <button disabled={verifying}
              onClick={() => { if(actionMode!=='flag'){setActionMode('flag');setComment('');}else if(comment.trim())handleAction('flagged');else toast.error('Add a reason'); }}
              data-testid="flag-btn"
              style={{ flex:'1 1 auto',height:36,padding:'0 12px',borderRadius:8,border:'1.5px solid rgba(245,158,11,0.4)',background:actionMode==='flag'?'rgba(245,158,11,0.12)':'rgba(245,158,11,0.06)',fontSize:12,fontWeight:700,color:'#d97706',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center',gap:4 }}>
              <Flag style={{width:12,height:12}}/>{actionMode==='flag'&&comment.trim()?'Confirm Flag':'Tag for Review'}
            </button>}
            <button disabled={!canVerify||verifying||!confirmed}
              onClick={() => { if(actionMode!=='reject'){setActionMode('reject');setComment('');}else if(comment.trim())handleAction('rejected');else toast.error('Add reason'); }}
              data-testid="reject-btn"
              style={{ flex:'1 1 auto',height:36,padding:'0 12px',borderRadius:8,border:'1.5px solid rgba(225,29,72,0.3)',background:actionMode==='reject'?'rgba(225,29,72,0.1)':'rgba(225,29,72,0.05)',fontSize:12,fontWeight:700,color:'#e11d48',cursor:canVerify&&confirmed?'pointer':'not-allowed',opacity:canVerify&&confirmed?1:0.4,display:'flex',alignItems:'center',justifyContent:'center',gap:4 }}>
              <XCircle style={{width:12,height:12}}/>{actionMode==='reject'&&comment.trim()?(waiting?'Confirm Final Reject':'Confirm Reject'):(waiting?'Final Reject':'Reject')}
            </button>
            <button disabled={!canVerify||verifying||!!actionMode||!confirmed}
              onClick={() => handleAction('checked')} data-testid="approve-btn"
              style={{ flex:'2 1 auto',height:36,padding:'0 12px',borderRadius:8,border:'none',
                background:canVerify&&!actionMode&&confirmed?'linear-gradient(135deg,#059669,#047857)':'#94a3b8',
                fontSize:12,fontWeight:700,color:'#fff',cursor:canVerify&&!actionMode&&confirmed?'pointer':'not-allowed',opacity:canVerify&&!actionMode&&confirmed?1:0.4,
                display:'flex',alignItems:'center',justifyContent:'center',gap:4 }}>
              {verifying?<Loader2 style={{width:12,height:12,animation:'spin 1s linear infinite'}}/>:<><CheckCircle style={{width:12,height:12}}/>Verify</>}
            </button>
            </>}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

const PAGE_SIZE = 50;
const getEntryNo     = (e) => e._ref||e.bill_no||e.challan_no||e.payment_no||e.expense_no||e.receipt_no||'-';
const getEntryAmount = (e) => e._generic ? e._amount : e.grand_total||e.total_amount||e.amount||e.net_amount||0;
const byOldest = (a, b) => { const x = a.created_at || '', y = b.created_at || ''; return x < y ? -1 : x > y ? 1 : 0; };

// One waiting entry in the list; drawn again only when its own entry changes.
const EntryCardView = ({ entry, user, canCheck, onVerify }) => {
  const cfg = { ...getModuleCfg(entry._module), ...(entry._label ? { label: entry._label } : {}) };
  const Icon = cfg.icon;
  return (
                <div
                  style={{ background:'#fff',borderRadius:14,padding:'14px 16px',transition:'box-shadow 0.15s',
                    border: entry.checked_status==='flagged' ? '1.5px solid rgba(245,158,11,0.25)' : '1px solid #e2e8f0',
                    borderLeft:`4px solid ${entry.checked_status==='flagged' ? '#f59e0b' : cfg.color}`,
                    boxShadow: entry.checked_status==='flagged' ? '0 2px 12px rgba(245,158,11,0.08)' : '0 2px 8px rgba(0,0,0,0.04)' }}
                  data-testid={`entry-${entry.id}`}
                  onMouseEnter={e=>e.currentTarget.style.boxShadow= entry.checked_status==='flagged'?'0 6px 24px rgba(245,158,11,0.14)':'0 6px 20px rgba(0,0,0,0.08)'}
                  onMouseLeave={e=>e.currentTarget.style.boxShadow= entry.checked_status==='flagged'?'0 2px 12px rgba(245,158,11,0.08)':'0 2px 8px rgba(0,0,0,0.04)'}>
                  <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:12 }}>
                    <div style={{ display:'flex',alignItems:'center',gap:12, flex:'1 1 220px',minWidth:0 }}>
                      <div style={{ width:42,height:42,borderRadius:11,flexShrink:0,
                        background: entry.checked_status==='flagged' ? 'rgba(245,158,11,0.1)' : cfg.bg,
                        display:'flex',alignItems:'center',justifyContent:'center' }}>
                        {entry.checked_status==='flagged'
                          ? <Flag style={{ width:20,height:20,color:'#d97706' }} />
                          : <Icon style={{ width:20,height:20,color:cfg.color }} />}
                      </div>
                      <div style={{ flex:1,minWidth:0 }}>
                        <div style={{ display:'flex',alignItems:'center',gap:6,flexWrap:'wrap',marginBottom:2 }}>
                          <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:cfg.bg,color:cfg.color,textTransform:'uppercase' }}>{cfg.label}</span>
                          <span style={{ fontSize:9,fontWeight:700,padding:'2px 8px',borderRadius:20,
                            background: entry.checked_status==='flagged' ? 'rgba(245,158,11,0.12)' : 'rgba(245,158,11,0.1)',
                            color: '#d97706' }}>
                            {entry.checked_status==='flagged' ? '⚑ 2nd Opinion Needed' : 'Unchecked'}
                          </span><LateTag entry={entry} testId={`entry-late-${entry.id}`} />
                        </div>
                        <p style={{ fontSize:14,fontWeight:800,color:'#0f172a',margin:0 }}>{getEntryNo(entry)}</p>
                        {(entry.company_challan_no || entry.company_challan_nos) && <p data-testid={`entry-company-challan-${entry.id}`} style={{ fontSize:11,color:'#475569',margin:'1px 0 0',wordBreak:'break-all' }}>Company Challan No: <b>{entry.company_challan_no || entry.company_challan_nos}</b>{(entry.vehicle_no || entry.vehicle_nos) ? ` · Vehicle ${entry.vehicle_no || entry.vehicle_nos}` : ''}</p>}
                        <div style={{ display:'flex',gap:12,marginTop:2,flexWrap:'wrap' }}>
                          {entry.party_name && <span style={{ fontSize:11,color:'#64748b',display:'flex',alignItems:'center',gap:3 }}><User style={{ width:10,height:10 }} />{entry.party_name}</span>}
                          {entry.site_name  && <span style={{ fontSize:11,color:'#64748b',display:'flex',alignItems:'center',gap:3 }}><MapPin style={{ width:10,height:10 }} />{entry.site_name}</span>}
                          {entry.operator_name && <span style={{ fontSize:11,color:'#94a3b8',display:'flex',alignItems:'center',gap:3 }}><Building2 style={{ width:10,height:10 }} />By: {entry.operator_name}</span>}
                          <span style={{ fontSize:11,color:'#94a3b8' }}>{formatDate(entry.created_at)}</span>
                        </div>
                        {/* 1st opinion — prominent in 2nd Opinion view */}
                        {entry.checked_status==='flagged' && <FirstOpinion entry={entry} testId={`entry-first-opinion-${entry.id}`} />}
                        {entry.checked_status!=='flagged' && entry.flag_reason && (
                          <div style={{ marginTop:7,padding:'6px 10px',
                            background:'linear-gradient(135deg,rgba(245,158,11,0.08),rgba(251,191,36,0.05))',
                            borderRadius:8,borderLeft:'3px solid #f59e0b',
                            display:'flex',alignItems:'flex-start',gap:5 }}>
                            <Flag style={{ width:10,height:10,color:'#d97706',flexShrink:0,marginTop:2 }} />
                            <p style={{ fontSize:11,fontWeight:600,color:'#92400e',margin:0,lineHeight:1.4 }}>
                              {entry.flag_reason}
                            </p>
                          </div>
                        )}
                        {!entry.flag_reason && entry.remarks && (
                          <p style={{ fontSize:10,color:'#94a3b8',margin:'3px 0 0',fontStyle:'italic' }}>
                            {entry.remarks.slice(0,60)}{entry.remarks.length>60?'…':''}
                          </p>
                        )}
                      </div>
                    </div>
                    <div style={{ display:'flex',alignItems:'center',justifyContent:'flex-end',flexWrap:'wrap',gap:12,minWidth:0,maxWidth:'100%' }}>
                      <div style={{ textAlign:'right' }}>
                        <p style={{ fontSize:20,fontWeight:900,color:'#0f172a',margin:0 }}>{formatCurrency(getEntryAmount(entry))}</p>
                        {entry._module === 'payments' && hasTds(entry) && <div className="flex flex-col items-end gap-0.5 mt-0.5"><TdsChip kind={kindOf(entry)} testId={`checking-tds-chip-${entry.id}`} />
                          {kindOf(entry) === 'payment_tds' && <span className="whitespace-nowrap text-[10px] font-semibold text-cyan-800">Individual TDS {rupees(entry.tds_amount)}</span>}</div>}
                      </div>
                      {canCheck && isMyEntry(entry, user) && (
                        <span data-testid={`maker-note-${entry.id}`} title="Maker-checker: apni entry khud check nahi hoti"
                          style={{ display:'inline-flex',alignItems:'center',gap:5,padding:'6px 10px',borderRadius:10,background:'rgba(79,70,229,0.07)',color:'#4338ca',fontSize:11,fontWeight:700,maxWidth:170,lineHeight:1.3 }}>
                          <ShieldCheck style={{width:13,height:13,flexShrink:0}}/>{MAKER_NOTE}
                        </span>
                      )}
                      {canCheck && !isMyEntry(entry, user) && isFirstChecker(entry, user) && (
                        <span data-testid={`first-note-${entry.id}`} title="2nd Opinion: pehla faisla karne wala dobara faisla nahi karta"
                          style={{ display:'inline-flex',alignItems:'center',gap:5,padding:'6px 10px',borderRadius:10,background:'rgba(245,158,11,0.1)',color:'#92400e',fontSize:11,fontWeight:700,maxWidth:190,lineHeight:1.3 }}>
                          <ShieldCheck style={{width:13,height:13,flexShrink:0}}/>{FIRST_NOTE}
                        </span>
                      )}
                      {canCheck && !isMyEntry(entry, user) && !isFirstChecker(entry, user) && (
                        <button
                          onClick={() => onVerify(entry)}
                          data-testid={`verify-${entry.id}`}
                          style={{ display:'flex',alignItems:'center',gap:6,padding:'8px 16px',borderRadius:10,
                            border: entry.checked_status==='flagged' ? '1.5px solid rgba(245,158,11,0.4)' : `1.5px solid ${cfg.color}44`,
                            background: entry.checked_status==='flagged' ? 'rgba(245,158,11,0.08)' : cfg.bg,
                            color: entry.checked_status==='flagged' ? '#d97706' : cfg.color,
                            fontSize:12,fontWeight:700,cursor:'pointer',transition:'all 0.15s',whiteSpace:'nowrap' }}
                          onMouseEnter={e=>{
                            const c = entry.checked_status==='flagged' ? '#d97706' : cfg.color;
                            e.currentTarget.style.background=c; e.currentTarget.style.color='#fff';
                          }}
                          onMouseLeave={e=>{
                            e.currentTarget.style.background = entry.checked_status==='flagged' ? 'rgba(245,158,11,0.08)' : cfg.bg;
                            e.currentTarget.style.color = entry.checked_status==='flagged' ? '#d97706' : cfg.color;
                          }}>
                          {entry.checked_status==='flagged'
                            ? <><ShieldCheck style={{width:14,height:14}}/>Review</>
                            : <><ShieldCheck style={{width:14,height:14}}/>Verify</>
                          }
                        </button>
                      )}
                    </div>
                  </div>
                </div>
  );
};
const EntryCard = memo(EntryCardView);

// Below the list when more entries match than are drawn: "Showing 50 of 1,097" and the next 50.
const ShowMore = ({ shown, total, onMore }) => (
  <div data-testid="checking-show-more-bar" style={{ display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:10,padding:'12px 16px',background:'#fff',borderRadius:14,border:'1px solid #e2e8f0' }}>
    <span data-testid="checking-showing-count" style={{ fontSize:12,fontWeight:700,color:'#475569' }}>
      Showing {shown.toLocaleString('en-IN')} of {total.toLocaleString('en-IN')}
    </span>
    <Button variant="outline" style={{ height:36,flex:'1 1 160px',maxWidth:260 }} onClick={onMore} data-testid="checking-show-more">
      Show {Math.min(PAGE_SIZE, total - shown)} more
    </Button>
  </div>
);

// ═══════════════════════════════════════════════════════════════════════════
const CheckingPage = () => {
  const { hasPermission, user } = useAuth();
  const { sites } = useSite();
  const [entries,         setEntries]         = useState([]);
  const [loading,         setLoading]         = useState(true);
  const [moduleFilter,    setModuleFilter]     = useState('');
  const [types,           setTypes]            = useState([]);
  const [showLegacy,      setShowLegacy]       = useState(false);
  const [legacyTotal,     setLegacyTotal]      = useState(0);
  const [capped,          setCapped]           = useState({});
  const [newestFirst,     setNewestFirst]      = useState(false); // owner: oldest first; a button turns the order
  const [siteFilter,      setSiteFilter]       = useState([]);
  const [searchText,      setSearchText]       = useState(''); // what the box shows, at once
  const [searchQuery,     setSearchQuery]      = useState(''); // what the list uses, 200 ms after the last key
  const [more,            setMore]             = useState({ key: '', count: PAGE_SIZE });
  const [searchHits,      setSearchHits]       = useState(null); // server search past the oldest 500 of a type
  const [loadTick,        setLoadTick]         = useState(0);
  const [dateFrom,        setDateFrom]         = useState('');
  const [dateTo,          setDateTo]           = useState('');
  const [showAdvanced,    setShowAdvanced]     = useState(false);
  const [activeEntry,     setActiveEntry]      = useState(null);
  const [viewMode,        setViewMode]         = useState(() => new URLSearchParams(window.location.search).get('view') === 'flagged' ? 'flagged' : 'all'); // 'all' | 'flagged' (owner banner opens 2nd Opinion)
  // Page session ID — persists within the same page lifecycle, resets on refresh
  const pageSessionRef = useRef(crypto.randomUUID ? crypto.randomUUID() : `ps-${Date.now()}-${Math.random().toString(36).slice(2,8)}`);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadEntries(); }, [moduleFilter, showLegacy, newestFirst]);

  useEffect(() => {
    const wait = setTimeout(() => setSearchQuery(searchText), 200);
    return () => clearTimeout(wait);
  }, [searchText]);

  // Waiting entries of a capped type that are not on screen (its total minus the 500 loaded: oldest, or newest when turned).
  const capRows = Object.entries(capped).map(([k, total]) => {
    const shown = entries.filter(e => e._module === k).length;
    return { k, total, shown, left: Math.max(0, total - shown) };
  });
  const notShown = capRows.reduce((sum, r) => sum + r.left, 0);

  // A type has more than 500 waiting: the search asks the server, so an entry past the oldest 500 is found too.
  const deepText = searchQuery.trim().length >= 2 && Object.keys(capped).length > 0 && !showLegacy ? searchQuery.trim() : '';
  useEffect(() => {
    if (!deepText) { setSearchHits(null); return undefined; }
    let live = true;
    // The text already waited 200 ms; together about the same 400 ms as before.
    const wait = setTimeout(() => {
      checkingAPI.getPendingEntries(moduleFilter || undefined, false, deepText, newestFirst)
        .then(r => live && setSearchHits(r.data.entries || []))
        .catch(() => live && toast.error('Search failed'));
    }, 200);
    return () => { live = false; clearTimeout(wait); };
  }, [deepText, moduleFilter, loadTick, newestFirst]);

  // Oldest waiting entry first; newest first when the checker turns the order.
  const ordered = useMemo(() => {
    const rows = [...(searchHits || entries)].sort(byOldest);
    return newestFirst ? rows.reverse() : rows;
  }, [entries, searchHits, newestFirst]);

  // Tabs, chips and the box answer at once; the list follows a moment later without holding the screen.
  const listView = useDeferredValue(viewMode);
  const listSites = useDeferredValue(siteFilter);
  const listQuery = useDeferredValue(searchQuery);

  const filteredEntries = useMemo(() => {
    let r = ordered;
    // View mode filter — strict separation
    if (listView === 'flagged') r = r.filter(e => e.checked_status === 'flagged');
    else r = r.filter(e => e.checked_status === 'unchecked'); // All Pending = strictly unchecked only
    // Other filters
    if (listSites.length) r = r.filter(e => listSites.includes(e._site_id || e.site_id));
    if (listQuery) {
      const q = listQuery.toLowerCase();
      r = r.filter(e =>
        (e._ref||e.bill_no||e.challan_no||e.payment_no||e.expense_no||'').toLowerCase().includes(q) ||
        [e.company_challan_no, e.vehicle_no, e.company_challan_nos, e.system_challan_nos, e.vehicle_nos,
         e.reference_no, e.receipt_no, e.ra_bill_no, e.cheque_no, e.supplier_invoice_no, e.advance_no].some(v => String(v||'').toLowerCase().includes(q)) ||
        (e.party_name||'').toLowerCase().includes(q) ||
        (e.site_name||'').toLowerCase().includes(q) ||
        (e.remarks||'').toLowerCase().includes(q) ||
        (e.flag_reason||'').toLowerCase().includes(q)
      );
    }
    const entryDay = e => (e.bill_date||e.challan_date||e.payment_date||e._date||e.advance_date||e.expense_date||e.receipt_date||e.salary_date||e.created_at||'').slice(0, 10);   // R-BUG-480
    if (dateFrom) r = r.filter(e => entryDay(e) >= dateFrom);
    if (dateTo)   r = r.filter(e => entryDay(e) <= dateTo);
    return r;
  }, [ordered, listSites, listQuery, dateFrom, dateTo, listView]);

  // The first 50 of the filtered list; any change of tab, module or filter starts again at 50.
  const moreKey = [viewMode, moduleFilter, showLegacy, siteFilter.join(','), searchQuery, dateFrom, dateTo].join('|');
  if (more.key !== moreKey) setMore({ key: moreKey, count: PAGE_SIZE });
  const shownCount = more.key === moreKey ? more.count : PAGE_SIZE;
  const listCount = useDeferredValue(shownCount);
  const shownEntries = useMemo(() => filteredEntries.slice(0, listCount), [filteredEntries, listCount]);
  const canCheck = hasPermission('checking_verify');
  // Site filter: the person's sites, plus any site of a waiting entry he can already see (a checker may have no site list).
  const siteOptions = useMemo(() => {
    const known = new Map((sites || []).map(s => [s.id, s.name]));
    const extra = new Map();
    entries.forEach(e => { const id = e._site_id || e.site_id; if (id && e.site_name && !known.has(id)) extra.set(id, e.site_name); });
    return [...known, ...[...extra].sort((a, b) => a[1].localeCompare(b[1]))].map(([value, label]) => ({ value, label }));
  }, [sites, entries]);

  const loadEntries = async () => {
    setLoading(true);
    try {
      const r = await checkingAPI.getPendingEntries(moduleFilter||undefined, showLegacy, undefined, newestFirst);
      setEntries(r.data.entries||[]);
      if (!moduleFilter) setTypes(r.data.types||[]);
      setLegacyTotal(r.data.legacy_total||0);
      setCapped(r.data.capped||{});
      setLoadTick(t => t + 1);
    } catch { toast.error('Failed to load pending entries'); }
    finally { setLoading(false); }
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen"
      style={{ background:'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }}
      data-testid="checking-page">

      <div className="max-w-5xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
          <div style={{ padding:'16px 20px',display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:12 }}>
            <div style={{ display:'flex',alignItems:'center',gap:12 }}>
              <div style={{ width:42,height:42,borderRadius:12,background:'linear-gradient(135deg,#e11d48,#be123c)',display:'flex',alignItems:'center',justifyContent:'center',boxShadow:'0 4px 14px rgba(225,29,72,0.3)' }}>
                <ShieldCheck style={{ width:20,height:20,color:'#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize:18,fontWeight:900,color:'#0f172a',margin:0 }}>Checking Dashboard</h1>
                <p style={{ fontSize:10,color:'#94a3b8',margin:'2px 0 0' }}>Verify and approve pending entries · Minimum {MIN_REVIEW_SECONDS}s review + confirmation enforced</p>
              </div>
            </div>
            <div style={{ display:'flex',alignItems:'center',gap:8 }}>
              <AlertCircle style={{ width:18,height:18,color:'#e11d48' }} />
              <span style={{ fontSize:18,fontWeight:900,color:'#0f172a' }} data-testid="pending-count">{entries.length + notShown}</span>
              <span style={{ fontSize:11,color:'#94a3b8',fontWeight:600 }}>Unchecked</span>
              {notShown > 0 && <span style={{ fontSize:11,color:'#94a3b8',fontWeight:600 }} data-testid="pending-count-shown">· {entries.length} on screen</span>}
            </div>
          </div>
        </FloatCard>

        {Object.keys(capped).length > 0 && (
          <p data-testid="checking-capped-note" style={{ fontSize:13,fontWeight:700,color:'#92400e',background:'#fffbeb',border:'1px solid #fde68a',borderRadius:10,padding:'10px 14px',margin:0 }}>
            {capRows.map(r => `${MODULE_CFG[r.k]?.label || r.k}: ${r.total} waiting · sabse ${newestFirst ? 'nayi' : 'purani'} ${r.shown} dikh rahi hain · ${r.left} aur baaki`).join('  |  ')}
            <span style={{ display:'block',fontSize:11,fontWeight:500,marginTop:2 }}>
              {newestFirst ? 'Nayi pehle dikh rahi hain.' : 'Inhe check karne par aage ki entries aayengi.'} "{newestFirst ? 'Purani pehle' : 'Nayi pehle'}" button se kram ulta karo; search se koi bhi waiting entry mil jaayegi.
            </span>
          </p>
        )}

        <RejectedStrip />

        {/* ── Tab bar: All Pending | 2nd Opinion ── */}
        <div style={{ display:'flex', gap:0, background:'#fff', borderRadius:14, border:'1px solid #e2e8f0', overflow:'hidden', boxShadow:'0 2px 8px rgba(0,0,0,0.04)' }}>
          {[
            { key:'all',     label:'All Pending',
              count: entries.filter(e => e.checked_status === 'unchecked').length,
              color:'#e11d48', bg:'#fff1f2' },
            { key:'flagged', label:'2nd Opinion',
              count: entries.filter(e => e.checked_status === 'flagged').length,
              color:'#d97706', bg:'#fffbeb', icon: Flag },
          ].map(tab => {
            const active = viewMode === tab.key;
            return (
              <button key={tab.key}
                onClick={() => setViewMode(tab.key)}
                data-testid={`tab-${tab.key}`}
                style={{ flex:1, display:'flex', alignItems:'center', justifyContent:'center', gap:8, padding:'13px 16px',
                  background: active ? tab.bg : 'transparent',
                  border:'none', cursor:'pointer', transition:'all 0.15s',
                  borderBottom: active ? `3px solid ${tab.color}` : '3px solid transparent' }}>
                {tab.icon && <tab.icon style={{ width:14, height:14, color: active ? tab.color : '#94a3b8' }} />}
                <span style={{ fontSize:13, fontWeight: active ? 800 : 600,
                  color: active ? tab.color : '#64748b' }}>
                  {tab.label}
                </span>
                {tab.count > 0 && (
                  <span style={{ fontSize:10, fontWeight:800, padding:'2px 7px', borderRadius:20,
                    background: active ? tab.color : '#e2e8f0',
                    color: active ? '#fff' : '#64748b' }}>
                    {tab.count}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Filters */}
        <div style={{ background:'#fff',borderRadius:16,border:'1px solid #e2e8f0',padding:'14px 16px',boxShadow:'0 2px 8px rgba(0,0,0,0.04)' }}>
          <div style={{ display:'flex',flexWrap:'wrap',alignItems:'center',gap:10 }}>
            <Select value={moduleFilter||'all'} onValueChange={v => setModuleFilter(v==='all'?'':v)}>
              <SelectTrigger style={{ width:200,height:36 }} data-testid="filter-module"><SelectValue placeholder="All Modules" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Modules</SelectItem>
                {types.map(t => <SelectItem key={t.key} value={t.key} data-testid={`filter-module-${t.key}`}>{t.label} ({t.count})</SelectItem>)}
              </SelectContent>
            </Select>
            <div style={{ flex:'0 0 160px' }}>
              <MultiSelectDropdown options={siteOptions} selected={siteFilter} onChange={setSiteFilter} placeholder="All Sites" allLabel="All Sites" data-testid="filter-site" />
            </div>
            <div style={{ position:'relative',flex:'1 1 200px',minWidth:180 }}>
              <Search style={{ position:'absolute',left:10,top:'50%',transform:'translateY(-50%)',width:14,height:14,color:'#94a3b8' }} />
              <Input value={searchText} onChange={e => setSearchText(e.target.value)} placeholder="Search ref no, party..." style={{ paddingLeft:32,height:36 }} data-testid="filter-search" />
            </div>
            <Button variant="outline" style={{ height:36 }} onClick={() => setShowAdvanced(v=>!v)}>
              <Filter style={{ width:14,height:14,marginRight:4 }} />{showAdvanced?'Less':'More'}
              <ChevronDown style={{ width:12,height:12,marginLeft:4 }} />
            </Button>
            <Button variant="outline" style={{ height:36 }} onClick={loadEntries}>Refresh</Button>
            <Button variant={newestFirst ? 'default' : 'outline'} style={{ height:36 }} onClick={() => setNewestFirst(v => !v)} data-testid="checking-order-toggle">
              <ArrowUpDown style={{ width:14,height:14,marginRight:4 }} />{newestFirst ? 'Purani pehle' : 'Nayi pehle'}
            </Button>
            {(legacyTotal > 0 || showLegacy) && (
              <Button variant={showLegacy ? 'default' : 'outline'} style={{ height:36 }} onClick={() => setShowLegacy(v => !v)} data-testid="filter-legacy">
                Purani: check nahi hui ({legacyTotal})
              </Button>
            )}
          </div>
          {showAdvanced && (
            <div style={{ display:'flex',flexWrap:'wrap',gap:12,marginTop:12,paddingTop:12,borderTop:'1px solid #f1f5f9' }}>
              <div><p style={{ fontSize:10,color:'#94a3b8',margin:'0 0 3px',fontWeight:700 }}>From</p><Input type="date" value={dateFrom} onChange={e=>setDateFrom(e.target.value)} style={{ height:36,width:140 }} /></div>
              <div><p style={{ fontSize:10,color:'#94a3b8',margin:'0 0 3px',fontWeight:700 }}>To</p><Input type="date" value={dateTo} onChange={e=>setDateTo(e.target.value)} style={{ height:36,width:140 }} /></div>
              <Button variant="ghost" style={{ alignSelf:'flex-end',height:36 }} onClick={() => { setSiteFilter([]); setSearchText(''); setSearchQuery(''); setDateFrom(''); setDateTo(''); }}>Clear</Button>
            </div>
          )}
        </div>

        {searchHits && (
          <p data-testid="checking-deep-search-note" style={{ fontSize:12,color:'#1e40af',background:'#eff6ff',border:'1px solid #bfdbfe',borderRadius:10,padding:'8px 12px',margin:'0 0 12px' }}>
            Search covers every waiting entry, not only the 500 on screen.
          </p>
        )}

        {/* Entry list */}
        {loading ? (
          <div style={{ display:'flex',justifyContent:'center',padding:'60px 0' }}>
            <Loader2 style={{ width:32,height:32,color:'#e11d48',animation:'spin 1s linear infinite' }} />
          </div>
        ) : filteredEntries.length === 0 ? (
          <FloatCard bg={listView==='flagged' ? 'linear-gradient(145deg,#fffbeb,#fef3c7)' : 'linear-gradient(145deg,#f0fdf4,#dcfce7)'}
            accent={listView==='flagged' ? '#d97706' : '#059669'} shadow={listView==='flagged' ? '217,119,6' : '5,150,105'}>
            <div style={{ padding:'52px 20px',textAlign:'center' }}>
              {listView === 'flagged'
                ? <Flag style={{ width:48,height:48,color:'#d97706',margin:'0 auto 14px' }} />
                : <CheckCircle style={{ width:48,height:48,color:'#059669',margin:'0 auto 14px' }} />}
              <h2 style={{ fontSize:16,fontWeight:900,color:'#0f172a',margin:'0 0 6px' }}>
                {listView === 'flagged' ? 'No 2nd Opinion Entries' : 'All Caught Up!'}
              </h2>
              <p style={{ fontSize:13,color:'#94a3b8',margin:0 }}>
                {listView === 'flagged' ? 'No entries need 2nd opinion right now.' : 'No unchecked entries pending verification.'}
              </p>
            </div>
          </FloatCard>
        ) : (
          <div style={{ display:'flex',flexDirection:'column',gap:10 }} data-testid="checking-entry-list">
            {shownEntries.map(entry => (
              <EntryCard key={`${entry._module}-${entry.id}`} entry={entry} user={user} canCheck={canCheck} onVerify={setActiveEntry} />
            ))}
            {filteredEntries.length > shownEntries.length && (
              <ShowMore shown={shownEntries.length} total={filteredEntries.length}
                onMore={() => setMore({ key: moreKey, count: shownCount + PAGE_SIZE })} />
            )}
          </div>
        )}
      </div>

      {/* Verify popup — opens when Verify clicked */}
      {activeEntry && (
        <VerifyPopup
          entry={activeEntry}
          onClose={() => setActiveEntry(null)}
          onVerified={() => { setActiveEntry(null); loadEntries(); }}
          pageSessionId={pageSessionRef.current}
        />
      )}

      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}@keyframes shimmer{0%{background-position:-200% 0}100%{background-position:200% 0}}`}</style>
    </div>
  );
};

export default CheckingPage;
