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

// ── Verify Popup (Issue 3 — beautiful + detailed) ─────────────────────────
const VerifyPopup = ({ entry, onClose, onVerified }) => {
  const [detail, setDetail]       = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(true);
  const [secondsLeft, setSecondsLeft]     = useState(MIN_REVIEW_SECONDS);
  const [comment, setComment]     = useState('');
  const [verifying, setVerifying] = useState(false);
  const [rejectMode, setRejectMode] = useState(false);
  const timerRef = useRef(null);
  const cfg = getModuleCfg(entry._module);
  const Icon = cfg.icon;
  const entryNo = entry.challan_no||entry.bill_no||entry.payment_no||entry.expense_no||entry.receipt_no||'-';
  const amount  = entry.grand_total||entry.total_amount||entry.amount||entry.net_amount||0;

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
    const detailKey = { bills:'bill', challans:'challan', payments:'payment', expenses:'expense', 'govt_receipts':'receipt' };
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
    if (secondsLeft > 0) { toast.error(`${secondsLeft} seconds remaining`); return; }
    setVerifying(true);
    try {
      await checkingAPI.verifyEntry(entry._module, entry.id, { checked_status: status, comment: comment||null });
      toast.success(status === 'checked' ? 'Entry verified ✓' : 'Entry rejected');
      onVerified();
    } catch (e) {
      const msg = e?.response?.data?.detail || 'Failed to verify';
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
      <DialogContent style={{ maxWidth:640, padding:0, overflow:'hidden', borderRadius:20, border:'none' }}>
        <DialogTitle style={{ position:'absolute', width:1, height:1, overflow:'hidden', clip:'rect(0,0,0,0)', whiteSpace:'nowrap' }}>
          Verify {cfg.label}: {entryNo}
        </DialogTitle>
        {/* ── Header ── */}
        <div style={{ background: cfg.accentBg, padding:'20px 24px', borderBottom:`2px solid ${cfg.color}22` }}>
          <div style={{ display:'flex',alignItems:'center',gap:12,marginBottom:4 }}>
            <div style={{ width:40,height:40,borderRadius:12,background:cfg.bg,display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
              <Icon style={{ width:20,height:20,color:cfg.color }} />
            </div>
            <div>
              <div style={{ display:'flex',alignItems:'center',gap:8,flexWrap:'wrap' }}>
                <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:cfg.bg,color:cfg.color,textTransform:'uppercase' }}>{cfg.label}</span>
                <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:'rgba(245,158,11,0.1)',color:'#d97706',textTransform:'uppercase' }}>Pending Verification</span>
              </div>
              <h2 style={{ fontSize:18,fontWeight:900,color:'#0f172a',margin:'3px 0 0',letterSpacing:'-0.02em' }} data-testid="popup-entry-no">{entryNo}</h2>
            </div>
            <div style={{ marginLeft:'auto', textAlign:'right' }}>
              <p style={{ fontSize:11,fontWeight:700,color:'#94a3b8',margin:0 }}>Total</p>
              <p style={{ fontSize:22,fontWeight:900,color:cfg.color,margin:0,letterSpacing:'-0.03em' }}>{formatCurrency(amount)}</p>
            </div>
          </div>

          {/* Meta row */}
          <div style={{ display:'flex',gap:16,marginTop:8,flexWrap:'wrap' }}>
            {entry.site_name && (
              <div style={{ display:'flex',alignItems:'center',gap:4,fontSize:11,color:'#64748b' }}>
                <MapPin style={{ width:12,height:12 }} />{entry.site_name}
              </div>
            )}
            {entry.party_name && (
              <div style={{ display:'flex',alignItems:'center',gap:4,fontSize:11,color:'#64748b' }}>
                <User style={{ width:12,height:12 }} />{entry.party_name}
              </div>
            )}
            <div style={{ display:'flex',alignItems:'center',gap:4,fontSize:11,color:'#64748b' }}>
              <Clock style={{ width:12,height:12 }} />{formatDate(entry.created_at)}
            </div>
          </div>
        </div>

        {/* ── Body ── */}
        <div style={{ padding:'20px 24px', maxHeight:340, overflowY:'auto' }}>
          {loadingDetail ? (
            <div style={{ display:'flex',justifyContent:'center',padding:'24px 0' }}>
              <Loader2 style={{ width:28,height:28,color:cfg.color,animation:'spin 1s linear infinite' }} />
            </div>
          ) : (
            <div className="space-y-4">
              {entry._module === 'bills' && detail && <BillDetail detail={detail} />}
              {entry._module === 'challans' && detail && <BillDetail detail={detail} />}
              {entry._module === 'payments' && detail && <PaymentDetail detail={detail} />}
              {!['bills','challans','payments'].includes(entry._module) && detail && <GenericDetail detail={detail} />}

              {/* Attachments */}
              {detail?.attachments?.length > 0 && (
                <div>
                  <p style={{ fontSize:11,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',marginBottom:8 }}>
                    Attachments ({detail.attachments.length})
                  </p>
                  <div style={{ display:'flex',gap:8,flexWrap:'wrap' }}>
                    {detail.attachments.map((att,i)=>(
                      <a key={i} href={`${API}/api/files/${detail.company_id}/${att.filename||att}`} target="_blank" rel="noopener noreferrer"
                        style={{ display:'flex',alignItems:'center',gap:6,padding:'6px 10px',background:'rgba(79,70,229,0.06)',borderRadius:8,fontSize:11,color:'#4f46e5',fontWeight:600,textDecoration:'none' }}>
                        <Paperclip style={{ width:12,height:12 }} />
                        {att.original_name||att.filename||`File ${i+1}`}
                      </a>
                    ))}
                  </div>
                </div>
              )}

              {/* Remarks */}
              {(entry.remarks||detail?.remarks) && (
                <div style={{ padding:'10px 12px',background:'#f8fafc',borderRadius:10,borderLeft:'3px solid #cbd5e1' }}>
                  <p style={{ fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 2px',textTransform:'uppercase' }}>Remarks</p>
                  <p style={{ fontSize:12,color:'#475569',margin:0 }}>{entry.remarks||detail?.remarks}</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* ── Footer: Timer + Actions ── */}
        <div style={{ padding:'16px 24px', background:'#f8fafc', borderTop:'1px solid #e2e8f0' }}>
          {/* Timer progress bar */}
          {secondsLeft > 0 ? (
            <div style={{ marginBottom:14 }}>
              <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:6 }}>
                <div style={{ display:'flex',alignItems:'center',gap:6,fontSize:12,fontWeight:700,color:'#d97706' }}>
                  <Timer style={{ width:14,height:14 }} />
                  Minimum review time: {secondsLeft}s remaining
                </div>
                <span style={{ fontSize:11,color:'#94a3b8' }}>{progressPct}% reviewed</span>
              </div>
              <div style={{ height:6,background:'#e2e8f0',borderRadius:3,overflow:'hidden' }}>
                <div style={{ height:'100%',width:`${progressPct}%`,background:'linear-gradient(90deg,#f97316,#eab308)',borderRadius:3,transition:'width 1s linear' }} />
              </div>
              <p style={{ fontSize:10,color:'#94a3b8',margin:'4px 0 0' }}>Please review all details carefully. Verify button enables after 30 seconds.</p>
            </div>
          ) : (
            <div style={{ display:'flex',alignItems:'center',gap:6,marginBottom:12,padding:'8px 12px',background:'rgba(5,150,105,0.08)',borderRadius:8 }}>
              <CheckCircle style={{ width:14,height:14,color:'#059669' }} />
              <span style={{ fontSize:12,fontWeight:700,color:'#059669' }}>Review complete — you may now verify</span>
            </div>
          )}

          {/* Comment */}
          {(rejectMode || canVerify) && (
            <Textarea value={comment} onChange={e => setComment(e.target.value)}
              placeholder={rejectMode ? "Reason for rejection (required)..." : "Add a verification note (optional)..."}
              rows={2} className="mb-3" data-testid="verify-comment"
              style={{ fontSize:12 }} />
          )}

          <div style={{ display:'flex',gap:10 }}>
            <Button variant="outline" onClick={onClose} style={{ flex:1 }}>Close</Button>
            <Button
              variant="outline"
              disabled={!canVerify || verifying}
              onClick={() => { setRejectMode(true); if (rejectMode && comment.trim()) handleAction('rejected'); }}
              style={{ flex:1, color:'#e11d48', borderColor:'#fecaca',
                opacity: canVerify ? 1 : 0.4, cursor: canVerify ? 'pointer' : 'not-allowed' }}
              data-testid="reject-btn">
              <XCircle style={{ width:14,height:14,marginRight:4 }} />
              {rejectMode && comment.trim() ? 'Confirm Reject' : 'Reject'}
            </Button>
            <Button
              disabled={!canVerify || verifying || (rejectMode && !comment.trim())}
              onClick={() => handleAction('checked')}
              style={{ flex:2, background: canVerify ? 'linear-gradient(135deg,#059669,#047857)' : '#94a3b8',
                color:'#fff', border:'none', opacity: canVerify ? 1 : 0.4,
                cursor: canVerify ? 'pointer' : 'not-allowed' }}
              data-testid="approve-btn">
              {verifying
                ? <Loader2 style={{ width:14,height:14,animation:'spin 1s linear infinite' }} />
                : <><CheckCircle style={{ width:14,height:14,marginRight:4 }} />Verify</>
              }
            </Button>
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

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadEntries(); }, [moduleFilter]);

  useEffect(() => {
    let r = [...entries];
    if (siteFilter.length) r = r.filter(e => siteFilter.includes(e.site_id));
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      r = r.filter(e =>
        (e.bill_no||e.challan_no||e.payment_no||e.expense_no||'').toLowerCase().includes(q) ||
        (e.party_name||'').toLowerCase().includes(q) ||
        (e.site_name||'').toLowerCase().includes(q) ||
        (e.remarks||'').toLowerCase().includes(q)
      );
    }
    if (dateFrom) r = r.filter(e => (e.bill_date||e.challan_date||e.payment_date||e.created_at||'') >= dateFrom);
    if (dateTo)   r = r.filter(e => (e.bill_date||e.challan_date||e.payment_date||e.created_at||'') <= dateTo);
    setFilteredEntries(r);
  }, [entries, siteFilter, searchQuery, dateFrom, dateTo]);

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
          <FloatCard bg="linear-gradient(145deg,#f0fdf4,#dcfce7)" accent="#059669" shadow="5,150,105">
            <div style={{ padding:'60px 20px',textAlign:'center' }}>
              <CheckCircle style={{ width:56,height:56,color:'#059669',margin:'0 auto 14px' }} />
              <h2 style={{ fontSize:16,fontWeight:900,color:'#0f172a',margin:'0 0 6px' }}>All Caught Up!</h2>
              <p style={{ fontSize:13,color:'#94a3b8',margin:0 }}>No unchecked entries pending verification.</p>
            </div>
          </FloatCard>
        ) : (
          <div style={{ display:'flex',flexDirection:'column',gap:10 }}>
            {filteredEntries.map(entry => {
              const cfg = getModuleCfg(entry._module);
              const Icon = cfg.icon;
              return (
                <div key={`${entry._module}-${entry.id}`}
                  style={{ background:'#fff',borderRadius:14,border:'1px solid #e2e8f0',padding:'14px 16px',
                    borderLeft:`4px solid ${cfg.color}`,boxShadow:'0 2px 8px rgba(0,0,0,0.04)',transition:'box-shadow 0.15s' }}
                  data-testid={`entry-${entry.id}`}
                  onMouseEnter={e=>e.currentTarget.style.boxShadow='0 6px 20px rgba(0,0,0,0.08)'}
                  onMouseLeave={e=>e.currentTarget.style.boxShadow='0 2px 8px rgba(0,0,0,0.04)'}>
                  <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:12 }}>
                    <div style={{ display:'flex',alignItems:'center',gap:12 }}>
                      <div style={{ width:42,height:42,borderRadius:11,background:cfg.bg,display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
                        <Icon style={{ width:20,height:20,color:cfg.color }} />
                      </div>
                      <div>
                        <div style={{ display:'flex',alignItems:'center',gap:6,flexWrap:'wrap',marginBottom:2 }}>
                          <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:cfg.bg,color:cfg.color,textTransform:'uppercase' }}>{cfg.label}</span>
                          <span style={{ fontSize:9,fontWeight:700,padding:'2px 8px',borderRadius:20,background:'rgba(245,158,11,0.1)',color:'#d97706' }}>Unchecked</span>
                        </div>
                        <p style={{ fontSize:14,fontWeight:800,color:'#0f172a',margin:0 }}>{getEntryNo(entry)}</p>
                        <div style={{ display:'flex',gap:12,marginTop:2,flexWrap:'wrap' }}>
                          {entry.party_name && <span style={{ fontSize:11,color:'#64748b',display:'flex',alignItems:'center',gap:3 }}><User style={{ width:10,height:10 }} />{entry.party_name}</span>}
                          {entry.site_name  && <span style={{ fontSize:11,color:'#64748b',display:'flex',alignItems:'center',gap:3 }}><MapPin style={{ width:10,height:10 }} />{entry.site_name}</span>}
                          <span style={{ fontSize:11,color:'#94a3b8' }}>{formatDate(entry.created_at)}</span>
                        </div>
                        {entry.remarks && <p style={{ fontSize:10,color:'#94a3b8',margin:'3px 0 0',fontStyle:'italic' }}>{entry.remarks.slice(0,60)}{entry.remarks.length>60?'…':''}</p>}
                      </div>
                    </div>
                    <div style={{ display:'flex',alignItems:'center',gap:14 }}>
                      <div style={{ textAlign:'right' }}>
                        <p style={{ fontSize:20,fontWeight:900,color:'#0f172a',margin:0 }}>{formatCurrency(getEntryAmount(entry))}</p>
                      </div>
                      {hasPermission('checking_verify') && (
                        <button
                          onClick={() => setActiveEntry(entry)}
                          data-testid={`verify-${entry.id}`}
                          style={{ display:'flex',alignItems:'center',gap:6,padding:'8px 16px',borderRadius:10,border:`1.5px solid ${cfg.color}44`,background:cfg.bg,color:cfg.color,fontSize:12,fontWeight:700,cursor:'pointer',transition:'all 0.15s' }}
                          onMouseEnter={e=>{e.currentTarget.style.background=cfg.color;e.currentTarget.style.color='#fff';}}
                          onMouseLeave={e=>{e.currentTarget.style.background=cfg.bg;e.currentTarget.style.color=cfg.color;}}>
                          <ShieldCheck style={{ width:14,height:14 }} />Verify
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

      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CheckingPage;
