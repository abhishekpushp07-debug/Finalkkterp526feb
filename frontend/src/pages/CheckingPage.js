import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useAuth } from '../context/AuthContext';
import { checkingAPI, formatCurrency, formatDate } from '../services/api';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import {
  CheckCircle, XCircle, AlertCircle, FileText, Receipt,
  CreditCard, Wallet, Clock, Filter, Timer, Search,
  Building2, MapPin, User, Package, ChevronDown, Loader2,
  Paperclip, ShieldCheck, Flag, Edit3, RotateCcw
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogTitle } from '../components/ui/dialog';
import { toast } from 'sonner';
import { useSite } from '../context/SiteContext';
import { Input } from '../components/ui/input';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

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
                  <td style={{ padding:'8px 10px',textAlign:'right',color:'#0f172a' }}>{formatCurrency(item.rate)}</td>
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

const PaymentDetail = ({ detail }) => (
  <div className="space-y-3">
    <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:12 }}>
      <div style={{ padding:'12px',background:'rgba(5,150,105,0.05)',borderRadius:10,border:'1px solid rgba(5,150,105,0.1)' }}>
        <p style={{ fontSize:10,fontWeight:700,color:'#94a3b8',margin:'0 0 3px',textTransform:'uppercase' }}>Amount Paid</p>
        <p style={{ fontSize:20,fontWeight:900,color:'#059669',margin:0 }}>{formatCurrency(detail.amount)}</p>
      </div>
      <div style={{ padding:'12px',background:'rgba(5,150,105,0.05)',borderRadius:10,border:'1px solid rgba(5,150,105,0.1)' }}>
        <p style={{ fontSize:10,fontWeight:700,color:'#94a3b8',margin:'0 0 3px',textTransform:'uppercase' }}>Mode</p>
        <p style={{ fontSize:14,fontWeight:700,color:'#059669',margin:0 }}>{detail.is_cash ? 'Cash' : 'Bank Transfer'}</p>
        {detail.reference_no && <p style={{ fontSize:11,color:'#64748b',margin:'2px 0 0' }}>Ref: {detail.reference_no}</p>}
      </div>
    </div>
    {detail.bill_references?.length > 0 && (
      <div>
        <p style={{ fontSize:11,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',marginBottom:6 }}>Against Bills</p>
        {detail.bill_references.map((br,i)=>(
          <div key={i} style={{ display:'flex',justifyContent:'space-between',padding:'6px 10px',background:'rgba(5,150,105,0.04)',borderRadius:8,marginBottom:4 }}>
            <span style={{ fontSize:12,fontWeight:600,color:'#0f172a' }}>{br.bill_no||br.bill_id}</span>
            <span style={{ fontSize:12,fontWeight:700,color:'#059669' }}>{formatCurrency(br.amount)}</span>
          </div>
        ))}
      </div>
    )}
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
const VerifyPopup = ({ entry, onClose, onVerified }) => {
  const navigate = useNavigate();
  const [detail, setDetail]           = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(true);
  const [secondsLeft, setSecondsLeft] = useState(null); // null = waiting for /open
  const [comment, setComment]         = useState('');
  const [verifying, setVerifying]     = useState(false);
  const [actionMode, setActionMode]   = useState(null);
  const timerRef   = useRef(null);
  const startedRef = useRef(false);
  const cfg    = getModuleCfg(entry._module);
  const Icon   = cfg.icon;
  const entryNo = entry.challan_no||entry.bill_no||entry.payment_no||entry.expense_no||entry.receipt_no||'-';
  const amount  = entry.grand_total||entry.total_amount||entry.amount||entry.net_amount||0;

  // Edit routes
  const editRoutes = { bills:`/bills/${entry.id}/edit`, challans:`/challans/${entry.id}/edit`, payments:`/payments/${entry.id}/edit`, expenses:`/expenses/${entry.id}/edit`, govt_receipts:`/receipts/${entry.id}/edit` };
  const editUrl = editRoutes[entry._module];

  // On mount: parallel — (1) call /open for timer, (2) fetch detail
  useEffect(() => {
    let mounted = true;

    // (1) /open — get remaining seconds
    checkingAPI.openEntry(entry._module, entry.id)
      .then(r => { if (mounted) setSecondsLeft(r.data?.remaining_seconds ?? 0); })
      .catch(() => { if (mounted) setSecondsLeft(0); });

    // (2) detail fetch
    const modMap = { bills:'bills', challans:'challans', payments:'payments', expenses:'expenses', govt_receipts:'govt-receipts' };
    const detailKey = { bills:'bill', challans:'challan', payments:'payment', expenses:'expense', govt_receipts:'receipt' };
    const mod = modMap[entry._module];
    if (mod) {
      api.get(`/api/${mod}/${entry.id}`)
        .then(r => { if (mounted) setDetail(r.data?.[detailKey[entry._module]] || r.data?.bill || r.data?.challan || r.data?.payment || r.data?.expense || r.data?.receipt || r.data || {}); })
        .catch(() => { if (mounted) setDetail({}); })
        .finally(() => { if (mounted) setLoadingDetail(false); });
    } else { setLoadingDetail(false); }

    return () => { mounted = false; clearInterval(timerRef.current); };
  }, []); // eslint-disable-line

  // Start countdown ONLY once secondsLeft is known from /open
  useEffect(() => {
    if (secondsLeft === null || startedRef.current) return;
    if (secondsLeft <= 0) return; // already done — no timer needed
    startedRef.current = true;
    timerRef.current = setInterval(() => {
      setSecondsLeft(s => {
        if (s === null || s <= 1) { clearInterval(timerRef.current); return 0; }
        return s - 1;
      });
    }, 1000);
    return () => clearInterval(timerRef.current);
  }, [secondsLeft]); // eslint-disable-line

  const handleAction = async (status) => {
    const sl = secondsLeft ?? 0;
    if ((status === 'checked' || status === 'rejected') && sl > 0) {
      toast.error(`${sl} seconds remaining`); return;
    }
    if ((status === 'rejected' || status === 'flagged') && !comment.trim()) {
      toast.error('Please add a reason'); return;
    }
    setVerifying(true);
    try {
      await checkingAPI.verifyEntry(entry._module, entry.id, { checked_status: status, comment: comment||null });
      const msgs = { checked:'Entry verified ✓', rejected:'Entry rejected', flagged:'Tagged for senior review' };
      toast.success(msgs[status]);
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

  const sl         = secondsLeft ?? MIN_REVIEW_SECONDS;
  const canVerify  = secondsLeft !== null && secondsLeft === 0;
  const progressPct = secondsLeft === null ? 0 : Math.round(((MIN_REVIEW_SECONDS - sl) / MIN_REVIEW_SECONDS) * 100);

  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent style={{ maxWidth:660, padding:0, overflow:'hidden', borderRadius:20, border:'none' }}>
        <DialogTitle style={{ position:'absolute', width:1, height:1, overflow:'hidden', clip:'rect(0,0,0,0)', whiteSpace:'nowrap' }}>
          Verify {cfg.label}: {entryNo}
        </DialogTitle>

        {/* ── HEADER — shows INSTANTLY from props, no API needed ── */}
        <div style={{ background:cfg.accentBg, padding:'16px 20px', borderBottom:`2px solid ${cfg.color}22` }}>
          <div style={{ display:'flex',alignItems:'center',gap:11,marginBottom:3 }}>
            <div style={{ width:38,height:38,borderRadius:11,background:cfg.bg,display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
              <Icon style={{ width:18,height:18,color:cfg.color }} />
            </div>
            <div style={{ flex:1,minWidth:0 }}>
              <div style={{ display:'flex',alignItems:'center',gap:7,flexWrap:'wrap' }}>
                <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:cfg.bg,color:cfg.color,textTransform:'uppercase' }}>{cfg.label}</span>
                <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,
                  background:'rgba(245,158,11,0.1)',color:'#d97706',textTransform:'uppercase' }}>
                  {entry.checked_status==='flagged' ? 'Flagged — 2nd Opinion' : 'Pending Verification'}
                </span>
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
            <div style={{ display:'flex',alignItems:'center',gap:3,fontSize:11,color:'#64748b' }}><Clock style={{width:10,height:10}}/>{formatDate(entry.created_at)}</div>
          </div>
          {entry.flag_reason && (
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
              {(entry._module==='bills'||entry._module==='challans') && detail && <BillDetail detail={detail} />}
              {entry._module==='payments' && detail && <PaymentDetail detail={detail} />}
              {!['bills','challans','payments'].includes(entry._module) && detail && <GenericDetail detail={detail} />}
              {detail?.attachments?.length > 0 && (
                <div>
                  <p style={{ fontSize:10,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',marginBottom:6 }}>Attachments ({detail.attachments.length})</p>
                  <div style={{ display:'flex',gap:6,flexWrap:'wrap' }}>
                    {detail.attachments.map((att,i)=>(
                      <a key={i} href={`${API}/api/files/${detail.company_id}/${att.filename||att}`} target="_blank" rel="noopener noreferrer"
                        style={{ display:'flex',alignItems:'center',gap:5,padding:'5px 10px',background:'rgba(79,70,229,0.06)',borderRadius:8,fontSize:11,color:'#4f46e5',fontWeight:600,textDecoration:'none' }}>
                        <Paperclip style={{width:10,height:10}}/>{att.original_name||att.filename||`File ${i+1}`}
                      </a>
                    ))}
                  </div>
                </div>
              )}
              {(entry.remarks||detail?.remarks) && (
                <div style={{ padding:'8px 10px',background:'#f8fafc',borderRadius:9,borderLeft:'3px solid #cbd5e1' }}>
                  <p style={{ fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 2px',textTransform:'uppercase' }}>Remarks</p>
                  <p style={{ fontSize:12,color:'#475569',margin:0 }}>{entry.remarks||detail?.remarks}</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* ── FOOTER: Timer + Actions ── */}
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

          {(actionMode || canVerify) && (
            <Textarea value={comment} onChange={e => setComment(e.target.value)}
              placeholder={actionMode==='reject'?'Rejection reason (required)...':actionMode==='flag'?'Flag reason (required)...':'Verification note (optional)...'}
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
            <button disabled={verifying}
              onClick={() => { if(actionMode!=='flag'){setActionMode('flag');setComment('');}else if(comment.trim())handleAction('flagged');else toast.error('Add a reason'); }}
              data-testid="flag-btn"
              style={{ flex:'1 1 auto',height:36,padding:'0 12px',borderRadius:8,border:'1.5px solid rgba(245,158,11,0.4)',background:actionMode==='flag'?'rgba(245,158,11,0.12)':'rgba(245,158,11,0.06)',fontSize:12,fontWeight:700,color:'#d97706',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center',gap:4 }}>
              <Flag style={{width:12,height:12}}/>{actionMode==='flag'&&comment.trim()?'Confirm Flag':'Tag for Review'}
            </button>
            <button disabled={!canVerify||verifying}
              onClick={() => { if(actionMode!=='reject'){setActionMode('reject');setComment('');}else if(comment.trim())handleAction('rejected');else toast.error('Add reason'); }}
              data-testid="reject-btn"
              style={{ flex:'1 1 auto',height:36,padding:'0 12px',borderRadius:8,border:'1.5px solid rgba(225,29,72,0.3)',background:actionMode==='reject'?'rgba(225,29,72,0.1)':'rgba(225,29,72,0.05)',fontSize:12,fontWeight:700,color:'#e11d48',cursor:canVerify?'pointer':'not-allowed',opacity:canVerify?1:0.4,display:'flex',alignItems:'center',justifyContent:'center',gap:4 }}>
              <XCircle style={{width:12,height:12}}/>{actionMode==='reject'&&comment.trim()?'Confirm Reject':'Reject'}
            </button>
            <button disabled={!canVerify||verifying||!!actionMode}
              onClick={() => handleAction('checked')} data-testid="approve-btn"
              style={{ flex:'2 1 auto',height:36,padding:'0 12px',borderRadius:8,border:'none',
                background:canVerify&&!actionMode?'linear-gradient(135deg,#059669,#047857)':'#94a3b8',
                fontSize:12,fontWeight:700,color:'#fff',cursor:canVerify&&!actionMode?'pointer':'not-allowed',opacity:canVerify&&!actionMode?1:0.4,
                display:'flex',alignItems:'center',justifyContent:'center',gap:4 }}>
              {verifying?<Loader2 style={{width:12,height:12,animation:'spin 1s linear infinite'}}/>:<><CheckCircle style={{width:12,height:12}}/>Verify</>}
            </button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

  // Edit page routing
  const editRoutes = { bills:`/bills/${entry.id}/edit`, challans:`/challans/${entry.id}/edit`, payments:`/payments/${entry.id}/edit`, expenses:`/expenses/${entry.id}/edit`, govt_receipts:`/receipts/${entry.id}/edit` };
  const editUrl = editRoutes[entry._module];

  // On mount: call /open and start countdown
  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const r = await checkingAPI.openEntry(entry._module, entry.id);
        const remaining = r.data?.remaining_seconds ?? MIN_REVIEW_SECONDS;
        if (mounted) setSecondsLeft(remaining);
      } catch { if (mounted) setSecondsLeft(MIN_REVIEW_SECONDS); }
    })();

    // Fetch full detail
    const modMap = { bills:'bills', challans:'challans', payments:'payments', expenses:'expenses', govt_receipts:'govt-receipts' };
    const mod = modMap[entry._module];
    const detailKey = { bills:'bill', challans:'challan', payments:'payment', expenses:'expense', govt_receipts:'receipt' };
    if (mod) {
      api.get(`/api/${mod}/${entry.id}`)
        .then(r => {
          const key = detailKey[entry._module];
          if (mounted) setDetail(r.data?.[key] || r.data?.bill || r.data?.challan || r.data?.payment || r.data?.expense || r.data?.receipt || r.data || {});
        })
        .catch(() => { if (mounted) setDetail({}); })
        .finally(() => { if (mounted) setLoadingDetail(false); });
    } else { setLoadingDetail(false); }

    return () => { mounted = false; };
  }, [entry.id, entry._module]);

  // Countdown timer
  useEffect(() => {
    if (secondsLeft <= 0) return;
    timerRef.current = setInterval(() => {
      setSecondsLeft(s => { if (s <= 1) { clearInterval(timerRef.current); return 0; } return s - 1; });
    }, 1000);
    return () => clearInterval(timerRef.current);
  }, [secondsLeft > 0 ? 1 : 0]); // eslint-disable-line

  const handleAction = async (status) => {
    if ((status === 'checked' || status === 'rejected') && secondsLeft > 0) {
      toast.error(`${secondsLeft} seconds remaining`); return;
    }
    if ((status === 'rejected' || status === 'flagged') && !comment.trim()) {
      toast.error('Please add a reason'); return;
    }
    setVerifying(true);
    try {
      await checkingAPI.verifyEntry(entry._module, entry.id, { checked_status: status, comment: comment||null });
      const msgs = { checked:'Entry verified ✓', rejected:'Entry rejected', flagged:'Tagged for senior review' };
      toast.success(msgs[status]);
      onVerified();
    } catch (e) {
      const msg = e?.response?.data?.detail || 'Failed';
      if (e?.response?.status === 429) {
        const match = msg.match(/(\d+) seconds/);
        if (match) setSecondsLeft(parseInt(match[1]));
      }
      toast.error(msg);
    } finally { setVerifying(false); }
  };

  const progressPct = Math.round(((MIN_REVIEW_SECONDS - secondsLeft) / MIN_REVIEW_SECONDS) * 100);
  const canVerify = secondsLeft === 0;

  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent style={{ maxWidth:660, padding:0, overflow:'hidden', borderRadius:20, border:'none' }}>
        <DialogTitle style={{ position:'absolute', width:1, height:1, overflow:'hidden', clip:'rect(0,0,0,0)', whiteSpace:'nowrap' }}>
          Verify {cfg.label}: {entryNo}
        </DialogTitle>

        {/* ── Header ── */}
        <div style={{ background: cfg.accentBg, padding:'18px 22px', borderBottom:`2px solid ${cfg.color}22` }}>
          <div style={{ display:'flex',alignItems:'center',gap:12,marginBottom:4 }}>
            <div style={{ width:40,height:40,borderRadius:12,background:cfg.bg,display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
              <Icon style={{ width:20,height:20,color:cfg.color }} />
            </div>
            <div style={{ flex:1,minWidth:0 }}>
              <div style={{ display:'flex',alignItems:'center',gap:8,flexWrap:'wrap' }}>
                <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:cfg.bg,color:cfg.color,textTransform:'uppercase' }}>{cfg.label}</span>
                <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,
                  background: entry.checked_status==='flagged' ? 'rgba(245,158,11,0.1)' : 'rgba(245,158,11,0.1)',
                  color: entry.checked_status==='flagged' ? '#d97706' : '#d97706',textTransform:'uppercase' }}>
                  {entry.checked_status==='flagged' ? 'Flagged for Review' : 'Pending Verification'}
                </span>
              </div>
              <h2 style={{ fontSize:17,fontWeight:900,color:'#0f172a',margin:'3px 0 0',letterSpacing:'-0.02em' }} data-testid="popup-entry-no">{entryNo}</h2>
            </div>
            <div style={{ textAlign:'right',flexShrink:0 }}>
              <p style={{ fontSize:10,fontWeight:700,color:'#94a3b8',margin:0 }}>Total</p>
              <p style={{ fontSize:20,fontWeight:900,color:cfg.color,margin:0,letterSpacing:'-0.03em' }}>{formatCurrency(amount)}</p>
            </div>
          </div>
          <div style={{ display:'flex',gap:14,marginTop:6,flexWrap:'wrap' }}>
            {entry.site_name && <div style={{ display:'flex',alignItems:'center',gap:4,fontSize:11,color:'#64748b' }}><MapPin style={{width:11,height:11}}/>{entry.site_name}</div>}
            {entry.party_name && <div style={{ display:'flex',alignItems:'center',gap:4,fontSize:11,color:'#64748b' }}><User style={{width:11,height:11}}/>{entry.party_name}</div>}
            <div style={{ display:'flex',alignItems:'center',gap:4,fontSize:11,color:'#64748b' }}><Clock style={{width:11,height:11}}/>{formatDate(entry.created_at)}</div>
          </div>
          {/* Flag reason if already flagged */}
          {entry.flag_reason && (
            <div style={{ marginTop:8,padding:'7px 10px',background:'rgba(245,158,11,0.1)',borderRadius:8,borderLeft:'3px solid #f59e0b' }}>
              <p style={{ fontSize:10,fontWeight:700,color:'#d97706',margin:'0 0 2px' }}>Flagged: </p>
              <p style={{ fontSize:11,color:'#92400e',margin:0 }}>{entry.flag_reason}</p>
            </div>
          )}
        </div>

        {/* ── Body ── */}
        <div style={{ padding:'18px 22px', maxHeight:300, overflowY:'auto' }}>
          {loadingDetail ? (
            <div style={{ display:'flex',justifyContent:'center',padding:'20px 0' }}>
              <Loader2 style={{ width:26,height:26,color:cfg.color,animation:'spin 1s linear infinite' }} />
            </div>
          ) : (
            <div className="space-y-4">
              {entry._module === 'bills'    && detail && <BillDetail    detail={detail} />}
              {entry._module === 'challans' && detail && <BillDetail    detail={detail} />}
              {entry._module === 'payments' && detail && <PaymentDetail detail={detail} />}
              {!['bills','challans','payments'].includes(entry._module) && detail && <GenericDetail detail={detail} />}
              {detail?.attachments?.length > 0 && (
                <div>
                  <p style={{ fontSize:11,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',marginBottom:7 }}>Attachments ({detail.attachments.length})</p>
                  <div style={{ display:'flex',gap:7,flexWrap:'wrap' }}>
                    {detail.attachments.map((att,i)=>(
                      <a key={i} href={`${API}/api/files/${detail.company_id}/${att.filename||att}`} target="_blank" rel="noopener noreferrer"
                        style={{ display:'flex',alignItems:'center',gap:5,padding:'5px 10px',background:'rgba(79,70,229,0.06)',borderRadius:8,fontSize:11,color:'#4f46e5',fontWeight:600,textDecoration:'none' }}>
                        <Paperclip style={{width:11,height:11}}/>{att.original_name||att.filename||`File ${i+1}`}
                      </a>
                    ))}
                  </div>
                </div>
              )}
              {(entry.remarks||detail?.remarks) && (
                <div style={{ padding:'9px 12px',background:'#f8fafc',borderRadius:10,borderLeft:'3px solid #cbd5e1' }}>
                  <p style={{ fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 2px',textTransform:'uppercase' }}>Remarks</p>
                  <p style={{ fontSize:12,color:'#475569',margin:0 }}>{entry.remarks||detail?.remarks}</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* ── Footer: Timer + Actions ── */}
        <div style={{ padding:'14px 22px', background:'#f8fafc', borderTop:'1px solid #e2e8f0' }}>
          {/* Timer */}
          {secondsLeft > 0 ? (
            <div style={{ marginBottom:12 }}>
              <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:5 }}>
                <div style={{ display:'flex',alignItems:'center',gap:5,fontSize:11,fontWeight:700,color:'#d97706' }}>
                  <Timer style={{width:13,height:13}}/> Review time: {secondsLeft}s remaining
                </div>
                <span style={{ fontSize:10,color:'#94a3b8' }}>{progressPct}% done</span>
              </div>
              <div style={{ height:5,background:'#e2e8f0',borderRadius:3,overflow:'hidden' }}>
                <div style={{ height:'100%',width:`${progressPct}%`,background:'linear-gradient(90deg,#f97316,#eab308)',borderRadius:3,transition:'width 1s linear' }}/>
              </div>
            </div>
          ) : (
            <div style={{ display:'flex',alignItems:'center',gap:5,marginBottom:10,padding:'6px 10px',background:'rgba(5,150,105,0.08)',borderRadius:7 }}>
              <CheckCircle style={{width:13,height:13,color:'#059669'}}/><span style={{ fontSize:11,fontWeight:700,color:'#059669' }}>Review complete — actions unlocked</span>
            </div>
          )}

          {/* Comment / Reason field */}
          {(actionMode || canVerify) && (
            <Textarea value={comment} onChange={e => setComment(e.target.value)}
              placeholder={
                actionMode === 'reject' ? 'Reason for rejection (required)...' :
                actionMode === 'flag'   ? 'Reason for flagging (required, will be shown to senior)...' :
                'Add a verification note (optional)...'
              }
              rows={2} className="mb-3" data-testid="verify-comment" style={{ fontSize:12 }} />
          )}

          {/* 5 Action buttons */}
          <div style={{ display:'flex',gap:8,flexWrap:'wrap' }}>
            {/* Close */}
            <button onClick={onClose} style={{ flex:'0 0 auto',height:38,padding:'0 16px',borderRadius:9,border:'1.5px solid #e2e8f0',background:'#fff',fontSize:12,fontWeight:600,color:'#64748b',cursor:'pointer' }}>
              Close
            </button>

            {/* Edit — navigate to edit page */}
            {editUrl && (
              <button onClick={() => { onClose(); navigate(editUrl); }}
                data-testid="edit-btn"
                style={{ flex:'1 1 auto',height:38,padding:'0 14px',borderRadius:9,border:'1.5px solid rgba(79,70,229,0.3)',background:'rgba(79,70,229,0.06)',fontSize:12,fontWeight:700,color:'#4f46e5',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center',gap:5 }}>
                <Edit3 style={{width:13,height:13}}/>Edit
              </button>
            )}

            {/* Tag for Review */}
            <button
              disabled={verifying}
              onClick={() => {
                if (actionMode !== 'flag') { setActionMode('flag'); setComment(''); }
                else if (comment.trim()) handleAction('flagged');
                else toast.error('Add a reason before flagging');
              }}
              data-testid="flag-btn"
              style={{ flex:'1 1 auto',height:38,padding:'0 14px',borderRadius:9,
                border:'1.5px solid rgba(245,158,11,0.4)',
                background: actionMode==='flag' ? 'rgba(245,158,11,0.12)' : 'rgba(245,158,11,0.06)',
                fontSize:12,fontWeight:700,color:'#d97706',cursor:'pointer',
                display:'flex',alignItems:'center',justifyContent:'center',gap:5 }}>
              <Flag style={{width:13,height:13}}/>
              {actionMode==='flag' && comment.trim() ? 'Confirm Flag' : 'Tag for Review'}
            </button>

            {/* Reject */}
            <button
              disabled={!canVerify || verifying}
              onClick={() => {
                if (actionMode !== 'reject') { setActionMode('reject'); setComment(''); }
                else if (comment.trim()) handleAction('rejected');
                else toast.error('Add rejection reason');
              }}
              data-testid="reject-btn"
              style={{ flex:'1 1 auto',height:38,padding:'0 14px',borderRadius:9,
                border:'1.5px solid rgba(225,29,72,0.3)',
                background: actionMode==='reject' ? 'rgba(225,29,72,0.1)' : 'rgba(225,29,72,0.05)',
                fontSize:12,fontWeight:700,color:'#e11d48',cursor: canVerify?'pointer':'not-allowed',
                opacity: canVerify?1:0.4,
                display:'flex',alignItems:'center',justifyContent:'center',gap:5 }}>
              <XCircle style={{width:13,height:13}}/>
              {actionMode==='reject' && comment.trim() ? 'Confirm Reject' : 'Reject'}
            </button>

            {/* Verify */}
            <button
              disabled={!canVerify || verifying || actionMode === 'reject' || actionMode === 'flag'}
              onClick={() => handleAction('checked')}
              data-testid="approve-btn"
              style={{ flex:'2 1 auto',height:38,padding:'0 14px',borderRadius:9,border:'none',
                background: canVerify && !actionMode ? 'linear-gradient(135deg,#059669,#047857)' : '#94a3b8',
                fontSize:12,fontWeight:700,color:'#fff',
                cursor: canVerify && !actionMode ? 'pointer' : 'not-allowed',
                opacity: canVerify && !actionMode ? 1 : 0.4,
                display:'flex',alignItems:'center',justifyContent:'center',gap:5 }}>
              {verifying ? <Loader2 style={{width:13,height:13,animation:'spin 1s linear infinite'}}/> : <><CheckCircle style={{width:13,height:13}}/>Verify</>}
            </button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

// ═══════════════════════════════════════════════════════════════════════════
const CheckingPage = () => {
  const { hasPermission } = useAuth();
  const { sites } = useSite();
  const navigate = useNavigate();
  const [entries,         setEntries]         = useState([]);
  const [filteredEntries, setFilteredEntries] = useState([]);
  const [loading,         setLoading]         = useState(true);
  const [moduleFilter,    setModuleFilter]     = useState('');
  const [siteFilter,      setSiteFilter]       = useState([]);
  const [searchQuery,     setSearchQuery]      = useState('');
  const [dateFrom,        setDateFrom]         = useState('');
  const [dateTo,          setDateTo]           = useState('');
  const [showAdvanced,    setShowAdvanced]     = useState(false);
  const [activeEntry,     setActiveEntry]      = useState(null); // Issue 2: popup-controlled
  const [viewMode,        setViewMode]         = useState('all'); // 'all' | 'flagged'

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadEntries(); }, [moduleFilter]);

  useEffect(() => {
    let r = [...entries];
    // View mode filter — strict separation
    if (viewMode === 'flagged') r = r.filter(e => e.checked_status === 'flagged');
    else r = r.filter(e => e.checked_status === 'unchecked'); // All Pending = strictly unchecked only
    // Other filters
    if (siteFilter.length) r = r.filter(e => siteFilter.includes(e.site_id));
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      r = r.filter(e =>
        (e.bill_no||e.challan_no||e.payment_no||e.expense_no||'').toLowerCase().includes(q) ||
        (e.party_name||'').toLowerCase().includes(q) ||
        (e.site_name||'').toLowerCase().includes(q) ||
        (e.remarks||'').toLowerCase().includes(q) ||
        (e.flag_reason||'').toLowerCase().includes(q)
      );
    }
    if (dateFrom) r = r.filter(e => (e.bill_date||e.challan_date||e.payment_date||e.created_at||'') >= dateFrom);
    if (dateTo)   r = r.filter(e => (e.bill_date||e.challan_date||e.payment_date||e.created_at||'') <= dateTo);
    setFilteredEntries(r);
  }, [entries, siteFilter, searchQuery, dateFrom, dateTo, viewMode]);

  const loadEntries = async () => {
    setLoading(true);
    try {
      const r = await checkingAPI.getPendingEntries(moduleFilter||undefined);
      setEntries(r.data.entries||[]);
    } catch { toast.error('Failed to load pending entries'); }
    finally { setLoading(false); }
  };

  const getEntryNo     = (e) => e.bill_no||e.challan_no||e.payment_no||e.expense_no||e.receipt_no||'-';
  const getEntryAmount = (e) => e.grand_total||e.total_amount||e.amount||e.net_amount||0;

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
                <p style={{ fontSize:10,color:'#94a3b8',margin:'2px 0 0' }}>Verify and approve pending entries · Minimum 30s review enforced</p>
              </div>
            </div>
            <div style={{ display:'flex',alignItems:'center',gap:8 }}>
              <AlertCircle style={{ width:18,height:18,color:'#e11d48' }} />
              <span style={{ fontSize:18,fontWeight:900,color:'#0f172a' }} data-testid="pending-count">{entries.length}</span>
              <span style={{ fontSize:11,color:'#94a3b8',fontWeight:600 }}>Unchecked</span>
            </div>
          </div>
        </FloatCard>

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
              <SelectTrigger style={{ width:160,height:36 }} data-testid="filter-module"><SelectValue placeholder="All Modules" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Modules</SelectItem>
                <SelectItem value="bills">Bills</SelectItem>
                <SelectItem value="challans">Challans</SelectItem>
                <SelectItem value="payments">Payments</SelectItem>
                <SelectItem value="expenses">Expenses</SelectItem>
                <SelectItem value="govt_receipts">Receipts</SelectItem>
              </SelectContent>
            </Select>
            <div style={{ flex:'0 0 160px' }}>
              <MultiSelectDropdown options={(sites||[]).map(s=>({value:s.id,label:s.name}))} selected={siteFilter} onChange={setSiteFilter} placeholder="All Sites" allLabel="All Sites" data-testid="filter-site" />
            </div>
            <div style={{ position:'relative',flex:'1 1 200px',minWidth:180 }}>
              <Search style={{ position:'absolute',left:10,top:'50%',transform:'translateY(-50%)',width:14,height:14,color:'#94a3b8' }} />
              <Input value={searchQuery} onChange={e => setSearchQuery(e.target.value)} placeholder="Search ref no, party..." style={{ paddingLeft:32,height:36 }} data-testid="filter-search" />
            </div>
            <Button variant="outline" style={{ height:36 }} onClick={() => setShowAdvanced(v=>!v)}>
              <Filter style={{ width:14,height:14,marginRight:4 }} />{showAdvanced?'Less':'More'}
              <ChevronDown style={{ width:12,height:12,marginLeft:4 }} />
            </Button>
            <Button variant="outline" style={{ height:36 }} onClick={loadEntries}>Refresh</Button>
          </div>
          {showAdvanced && (
            <div style={{ display:'flex',flexWrap:'wrap',gap:12,marginTop:12,paddingTop:12,borderTop:'1px solid #f1f5f9' }}>
              <div><p style={{ fontSize:10,color:'#94a3b8',margin:'0 0 3px',fontWeight:700 }}>From</p><Input type="date" value={dateFrom} onChange={e=>setDateFrom(e.target.value)} style={{ height:36,width:140 }} /></div>
              <div><p style={{ fontSize:10,color:'#94a3b8',margin:'0 0 3px',fontWeight:700 }}>To</p><Input type="date" value={dateTo} onChange={e=>setDateTo(e.target.value)} style={{ height:36,width:140 }} /></div>
              <Button variant="ghost" style={{ alignSelf:'flex-end',height:36 }} onClick={() => { setSiteFilter([]); setSearchQuery(''); setDateFrom(''); setDateTo(''); }}>Clear</Button>
            </div>
          )}
        </div>

        {/* Entry list */}
        {loading ? (
          <div style={{ display:'flex',justifyContent:'center',padding:'60px 0' }}>
            <Loader2 style={{ width:32,height:32,color:'#e11d48',animation:'spin 1s linear infinite' }} />
          </div>
        ) : filteredEntries.length === 0 ? (
          <FloatCard bg={viewMode==='flagged' ? 'linear-gradient(145deg,#fffbeb,#fef3c7)' : 'linear-gradient(145deg,#f0fdf4,#dcfce7)'}
            accent={viewMode==='flagged' ? '#d97706' : '#059669'} shadow={viewMode==='flagged' ? '217,119,6' : '5,150,105'}>
            <div style={{ padding:'52px 20px',textAlign:'center' }}>
              {viewMode === 'flagged'
                ? <Flag style={{ width:48,height:48,color:'#d97706',margin:'0 auto 14px' }} />
                : <CheckCircle style={{ width:48,height:48,color:'#059669',margin:'0 auto 14px' }} />}
              <h2 style={{ fontSize:16,fontWeight:900,color:'#0f172a',margin:'0 0 6px' }}>
                {viewMode === 'flagged' ? 'No Flagged Entries' : 'All Caught Up!'}
              </h2>
              <p style={{ fontSize:13,color:'#94a3b8',margin:0 }}>
                {viewMode === 'flagged' ? 'No entries need 2nd opinion right now.' : 'No unchecked entries pending verification.'}
              </p>
            </div>
          </FloatCard>
        ) : (
          <div style={{ display:'flex',flexDirection:'column',gap:10 }}>
            {filteredEntries.map(entry => {
              const cfg = getModuleCfg(entry._module);
              const Icon = cfg.icon;
              return (
                <div key={`${entry._module}-${entry.id}`}
                  style={{ background:'#fff',borderRadius:14,padding:'14px 16px',transition:'box-shadow 0.15s',
                    border: entry.checked_status==='flagged' ? '1.5px solid rgba(245,158,11,0.25)' : '1px solid #e2e8f0',
                    borderLeft:`4px solid ${entry.checked_status==='flagged' ? '#f59e0b' : cfg.color}`,
                    boxShadow: entry.checked_status==='flagged' ? '0 2px 12px rgba(245,158,11,0.08)' : '0 2px 8px rgba(0,0,0,0.04)' }}
                  data-testid={`entry-${entry.id}`}
                  onMouseEnter={e=>e.currentTarget.style.boxShadow= entry.checked_status==='flagged'?'0 6px 24px rgba(245,158,11,0.14)':'0 6px 20px rgba(0,0,0,0.08)'}
                  onMouseLeave={e=>e.currentTarget.style.boxShadow= entry.checked_status==='flagged'?'0 2px 12px rgba(245,158,11,0.08)':'0 2px 8px rgba(0,0,0,0.04)'}>
                  <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:12 }}>
                    <div style={{ display:'flex',alignItems:'center',gap:12, flex:1,minWidth:0 }}>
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
                          </span>
                        </div>
                        <p style={{ fontSize:14,fontWeight:800,color:'#0f172a',margin:0 }}>{getEntryNo(entry)}</p>
                        <div style={{ display:'flex',gap:12,marginTop:2,flexWrap:'wrap' }}>
                          {entry.party_name && <span style={{ fontSize:11,color:'#64748b',display:'flex',alignItems:'center',gap:3 }}><User style={{ width:10,height:10 }} />{entry.party_name}</span>}
                          {entry.site_name  && <span style={{ fontSize:11,color:'#64748b',display:'flex',alignItems:'center',gap:3 }}><MapPin style={{ width:10,height:10 }} />{entry.site_name}</span>}
                          <span style={{ fontSize:11,color:'#94a3b8' }}>{formatDate(entry.created_at)}</span>
                        </div>
                        {/* Flag reason — prominent in 2nd Opinion view */}
                        {entry.flag_reason && (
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
                    <div style={{ display:'flex',alignItems:'center',gap:12,flexShrink:0 }}>
                      <div style={{ textAlign:'right' }}>
                        <p style={{ fontSize:20,fontWeight:900,color:'#0f172a',margin:0 }}>{formatCurrency(getEntryAmount(entry))}</p>
                      </div>
                      {hasPermission('checking_verify') && (
                        <button
                          onClick={() => setActiveEntry(entry)}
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
            })}
          </div>
        )}
      </div>

      {/* Verify popup — opens when Verify clicked */}
      {activeEntry && (
        <VerifyPopup
          entry={activeEntry}
          onClose={() => setActiveEntry(null)}
          onVerified={() => { setActiveEntry(null); loadEntries(); }}
        />
      )}

      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}@keyframes shimmer{0%{background-position:-200% 0}100%{background-position:200% 0}}`}</style>
    </div>
  );
};

export default CheckingPage;
