import React, { useState, useEffect } from 'react';
import axios from '../services/managedAxios';
import { Send, Trash2, Loader2, Megaphone, Eye } from 'lucide-react';
import { toast } from 'sonner';
import { C } from '../components/CeoLayout';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const TYPE_CFG = {
  announcement: { emoji:'📢', label:'Announcement', accent:'#0a84ff', bg:'rgba(10,132,255,0.08)' },
  offer:        { emoji:'🎁', label:'Offer',         accent:'#30d158', bg:'rgba(48,209,88,0.08)'  },
  warning:      { emoji:'⚠️', label:'Warning',       accent:'#ffd60a', bg:'rgba(255,214,10,0.08)' },
  tip:          { emoji:'💡', label:'Tip',            accent:'#bf5af2', bg:'rgba(191,90,242,0.08)' },
  maintenance:  { emoji:'🔧', label:'Maintenance',   accent:'#ff9f0a', bg:'rgba(255,159,10,0.08)' },
};

const TARGET_CFG = {
  all:          { label:'All Active Companies',     color:C.text },
  healthy:      { label:'Healthy (score ≥ 70)',     color:'#30d158' },
  atrisk:       { label:'At Risk (40–69)',           color:'#ffd60a' },
  critical:     { label:'Critical (< 40)',           color:'#ff3b30' },
  inactive_7d:  { label:'Inactive 7+ days',          color:'#ff9f0a' },
  inactive_30d: { label:'Inactive 30+ days',         color:'#ff3b30' },
};

/* ── Message Preview Card ─────────────────────────────────────────────────── */
const PreviewCard = ({ form }) => {
  const t = TYPE_CFG[form.type] || TYPE_CFG.announcement;
  if (!form.title && !form.message) return (
    <div style={{ textAlign:'center',padding:'48px 20px',color:C.textMuted,fontSize:12 }}>
      Preview will appear here as you type
    </div>
  );
  return (
    <div style={{ borderRadius:14,overflow:'hidden',border:`1px solid ${t.accent}25` }}>
      {/* Type bar */}
      <div style={{ padding:'8px 14px',background:t.bg,display:'flex',alignItems:'center',gap:8 }}>
        <span style={{ fontSize:16 }}>{form.emoji||t.emoji}</span>
        <span style={{ fontSize:10,fontWeight:800,color:t.accent,textTransform:'uppercase',letterSpacing:'0.1em' }}>
          {t.label}
        </span>
        <span style={{ marginLeft:'auto',fontSize:9,color:C.textMuted }}>From SitePe</span>
      </div>
      {/* Content */}
      <div style={{ padding:'16px',background:'rgba(255,255,255,0.03)' }}>
        <h3 style={{ fontSize:15,fontWeight:800,color:C.text,margin:'0 0 8px',letterSpacing:'-0.01em' }}>
          {form.title || 'Your title here'}
        </h3>
        <p style={{ fontSize:12,color:C.textSub,margin:'0 0 12px',lineHeight:1.6 }}>
          {form.message || 'Your message will appear here...'}
        </p>
        {form.cta_label && (
          <div style={{ display:'inline-block',padding:'7px 16px',borderRadius:8,
            background:t.accent,fontSize:11,fontWeight:700,color:'#000' }}>
            {form.cta_label} →
          </div>
        )}
      </div>
    </div>
  );
};

/* ── Sent broadcast card ───────────────────────────────────────────────────── */
const BroadcastCard = ({ bc, onDelete }) => {
  const t = TYPE_CFG[bc.type] || TYPE_CFG.announcement;
  return (
    <div style={{ borderRadius:12,padding:'14px 16px',background:C.bgCard,
      border:`1px solid ${C.border}`,transition:'border-color 0.12s' }}
      onMouseEnter={e=>e.currentTarget.style.borderColor=C.borderHi}
      onMouseLeave={e=>e.currentTarget.style.borderColor=C.border}>
      <div style={{ display:'flex',alignItems:'flex-start',justifyContent:'space-between',gap:10 }}>
        <div style={{ display:'flex',alignItems:'center',gap:9,flex:1,minWidth:0 }}>
          <div style={{ width:34,height:34,borderRadius:9,background:t.bg,flexShrink:0,
            display:'flex',alignItems:'center',justifyContent:'center',fontSize:16 }}>
            {bc.emoji||t.emoji}
          </div>
          <div style={{ minWidth:0 }}>
            <div style={{ display:'flex',alignItems:'center',gap:7,marginBottom:2,flexWrap:'wrap' }}>
              <p style={{ fontSize:13,fontWeight:700,color:C.text,margin:0,
                overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap',maxWidth:280 }}>{bc.title}</p>
              <span style={{ fontSize:8,fontWeight:800,padding:'2px 7px',borderRadius:20,
                background:t.bg,color:t.accent,textTransform:'uppercase',flexShrink:0 }}>{t.label}</span>
            </div>
            <p style={{ fontSize:11,color:C.textMuted,margin:0,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap',maxWidth:360 }}>
              {bc.message}
            </p>
          </div>
        </div>
        <div style={{ display:'flex',gap:8,flexShrink:0,alignItems:'center' }}>
          <div style={{ textAlign:'right' }}>
            <p style={{ fontSize:9,color:C.textMuted,margin:0 }}>{bc.recipient_count} companies</p>
            <p style={{ fontSize:9,color:C.textMuted,margin:'1px 0 0' }}>{bc.created_at?.slice(0,10)}</p>
          </div>
          <button onClick={() => onDelete(bc.id)}
            style={{ width:30,height:30,borderRadius:7,border:`1px solid ${C.border}`,
              background:'transparent',cursor:'pointer',display:'flex',alignItems:'center',
              justifyContent:'center',transition:'all 0.12s' }}
            onMouseEnter={e=>{e.currentTarget.style.borderColor='#ff3b30';e.currentTarget.style.background='rgba(255,59,48,0.08)';}}
            onMouseLeave={e=>{e.currentTarget.style.borderColor=C.border;e.currentTarget.style.background='transparent';}}>
            <Trash2 style={{ width:13,height:13,color:'#ff3b30' }}/>
          </button>
        </div>
      </div>
    </div>
  );
};

const CeoBroadcastPage = () => {
  const [broadcasts, setBroadcasts] = useState([]);
  const [loading, setLoading]     = useState(true);
  const [sending, setSending]     = useState(false);
  const [tab, setTab]             = useState('compose'); // compose | sent

  const [form, setForm] = useState({
    title:'', message:'', type:'announcement', target:'all',
    emoji:'', cta_label:'', cta_url:'', company_ids:[], expires_at:'',
  });

  const load = async () => {
    setLoading(true);
    try { const r = await api.get('/api/ceo/broadcasts?limit=30'); setBroadcasts(r.data.broadcasts||[]); }
    catch {} finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const send = async () => {
    if (!form.title.trim() || !form.message.trim()) {
      toast.error('Title and message are required'); return;
    }
    setSending(true);
    try {
      const payload = { ...form };
      if (payload.emoji) {} else delete payload.emoji;
      if (!payload.cta_label) delete payload.cta_label;
      if (!payload.cta_url)   delete payload.cta_url;
      if (!payload.expires_at) delete payload.expires_at;
      if (payload.target !== 'specific') delete payload.company_ids;
      const r = await api.post('/api/ceo/broadcasts', payload);
      toast.success(`Broadcast sent to ${r.data.recipient_count} companies!`);
      setForm({title:'',message:'',type:'announcement',target:'all',emoji:'',cta_label:'',cta_url:'',company_ids:[],expires_at:''});
      setTab('sent');
      await load();
    } catch (e) {
      toast.error(e?.response?.data?.detail || 'Failed to send');
    } finally { setSending(false); }
  };

  const deleteBc = async (id) => {
    try {
      await api.delete(`/api/ceo/broadcasts/${id}`);
      toast.success('Broadcast deleted');
      setBroadcasts(prev => prev.filter(b=>b.id!==id));
    } catch { toast.error('Delete failed'); }
  };

  const F = ({ label, children }) => (
    <div style={{ marginBottom:16 }}>
      <label style={{ fontSize:9,fontWeight:700,color:C.label,display:'block',marginBottom:6,
        textTransform:'uppercase',letterSpacing:'0.1em' }}>{label}</label>
      {children}
    </div>
  );

  const inp = (field, placeholder, multiline=false) => {
    const common = {
      value:    form[field],
      onChange: e => setForm(p=>({...p,[field]:e.target.value})),
      placeholder,
      style: {
        width:'100%',background:'rgba(255,255,255,0.05)',border:`1px solid ${C.border}`,
        borderRadius:8,color:C.text,outline:'none',fontSize:12,fontFamily:'inherit',
        boxSizing:'border-box',padding: multiline?'10px 12px':'0 12px',
        height: multiline?undefined:36, resize: multiline?'vertical':'none',
      },
      onFocus: e => e.target.style.borderColor=C.borderHi,
      onBlur:  e => e.target.style.borderColor=C.border,
    };
    if (multiline) return <textarea {...common} rows={4} />;
    return <input type="text" {...common} />;
  };

  return (
    <div data-testid="ceo-broadcast-page" style={{ fontFamily:"'Manrope','Inter',sans-serif", maxWidth:1100 }}>
      {/* Header */}
      <div style={{ marginBottom:20,display:'flex',alignItems:'center',gap:14 }}>
        <div style={{ width:40,height:40,borderRadius:11,background:'rgba(10,132,255,0.1)',
          border:`1px solid rgba(10,132,255,0.2)`,display:'flex',alignItems:'center',justifyContent:'center' }}>
          <Megaphone style={{ width:18,height:18,color:C.blue }}/>
        </div>
        <div>
          <h1 style={{ fontSize:22,fontWeight:900,color:C.text,margin:0,letterSpacing:'-0.02em' }}>Broadcasts</h1>
          <p style={{ fontSize:11,color:C.textMuted,margin:'2px 0 0' }}>Send styled messages + offers to companies</p>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display:'flex',gap:0,marginBottom:20,background:C.bgCard,
        borderRadius:10,border:`1px solid ${C.border}`,overflow:'hidden',maxWidth:300 }}>
        {[{k:'compose',label:'Compose'},{ k:'sent',label:`Sent (${broadcasts.length})`}].map(t=>(
          <button key={t.k} onClick={()=>setTab(t.k)}
            style={{ flex:1,padding:'9px',border:'none',cursor:'pointer',fontSize:11,fontWeight:700,
              background:tab===t.k?'rgba(255,255,255,0.08)':'transparent',
              color:tab===t.k?C.text:C.textSub,
              borderBottom:tab===t.k?`2px solid ${C.blue}`:'2px solid transparent',transition:'all 0.12s' }}>
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'compose' && (
        <div className="grid grid-cols-1 md:grid-cols-2" style={{ gap:20 }}>
          {/* Composer */}
          <div style={{ background:C.bgCard,borderRadius:14,padding:'22px',border:`1px solid ${C.border}` }}>
            <p style={{ fontSize:11,fontWeight:700,color:C.label,margin:'0 0 16px',
              textTransform:'uppercase',letterSpacing:'0.1em' }}>Compose Message</p>

            {/* Type selector */}
            <F label="Message Type">
              <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(84px,1fr))',gap:6 }}>
                {Object.entries(TYPE_CFG).map(([k,v])=>(
                  <button key={k} onClick={()=>setForm(p=>({...p,type:k,emoji:v.emoji}))}
                    style={{ padding:'7px 4px',borderRadius:8,border:`1px solid ${form.type===k?v.accent:C.border}`,
                      background:form.type===k?v.bg:'transparent',cursor:'pointer',transition:'all 0.12s',
                      fontSize:9,fontWeight:700,color:form.type===k?v.accent:C.textMuted,textAlign:'center' }}>
                    <div style={{ fontSize:18,marginBottom:2 }}>{v.emoji}</div>
                    {v.label}
                  </button>
                ))}
              </div>
            </F>

            <F label="Target Audience">
              <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:5 }}>
                {Object.entries(TARGET_CFG).map(([k,v])=>(
                  <button key={k} onClick={()=>setForm(p=>({...p,target:k}))}
                    style={{ padding:'7px 10px',borderRadius:7,border:`1px solid ${form.target===k?v.color:C.border}`,
                      background:form.target===k?`${v.color}12`:'transparent',cursor:'pointer',
                      fontSize:10,fontWeight:600,color:form.target===k?v.color:C.textSub,textAlign:'left',
                      transition:'all 0.12s' }}>
                    {v.label}
                  </button>
                ))}
              </div>
            </F>

            <F label="Title *">{inp('title','e.g. New Feature Available!')}</F>
            <F label="Message *">{inp('message','Write your message here...', true)}</F>

            <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:10 }}>
              <F label="CTA Button Text">{inp('cta_label','e.g. View Now')}</F>
              <F label="CTA URL">{inp('cta_url','/market-rates')}</F>
            </div>

            <F label="Custom Emoji">{inp('emoji','🚀 💎 🎯 ✨')}</F>

            <button onClick={send} disabled={sending||!form.title||!form.message}
              style={{ width:'100%',height:44,borderRadius:10,border:'none',
                background: !sending&&form.title&&form.message
                  ? `linear-gradient(135deg,${TYPE_CFG[form.type]?.accent||C.blue},${C.blue})`
                  : 'rgba(255,255,255,0.08)',
                fontSize:13,fontWeight:800,
                color: !sending&&form.title&&form.message ? '#000' : C.textMuted,
                cursor: !sending&&form.title&&form.message ? 'pointer' : 'not-allowed',
                display:'flex',alignItems:'center',justifyContent:'center',gap:8,transition:'all 0.15s' }}>
              {sending
                ? <><Loader2 style={{ width:15,height:15,animation:'spin 1s linear infinite' }}/>Sending…</>
                : <><Send style={{ width:15,height:15 }}/>Send Broadcast</>
              }
            </button>
          </div>

          {/* Preview */}
          <div>
            <p style={{ fontSize:9,fontWeight:700,color:C.label,margin:'0 0 12px',
              textTransform:'uppercase',letterSpacing:'0.1em' }}>Live Preview</p>
            <div style={{ background:C.bgCard,borderRadius:14,padding:'20px',
              border:`1px solid ${C.border}`,marginBottom:14 }}>
              <PreviewCard form={form} />
            </div>
            {/* Target info */}
            <div style={{ background:C.bgCard,borderRadius:10,padding:'12px 14px',border:`1px solid ${C.border}` }}>
              <p style={{ fontSize:10,fontWeight:700,color:C.label,margin:'0 0 5px',textTransform:'uppercase',letterSpacing:'0.08em' }}>
                Broadcast Details
              </p>
              <div style={{ display:'flex',flexDirection:'column',gap:5 }}>
                <div style={{ display:'flex',justifyContent:'space-between' }}>
                  <span style={{ fontSize:11,color:C.textMuted }}>Type</span>
                  <span style={{ fontSize:11,fontWeight:700,color:TYPE_CFG[form.type]?.accent||C.text }}>
                    {TYPE_CFG[form.type]?.label||'—'}
                  </span>
                </div>
                <div style={{ display:'flex',justifyContent:'space-between' }}>
                  <span style={{ fontSize:11,color:C.textMuted }}>Target</span>
                  <span style={{ fontSize:11,fontWeight:700,color:TARGET_CFG[form.target]?.color||C.text }}>
                    {TARGET_CFG[form.target]?.label||'—'}
                  </span>
                </div>
                <div style={{ display:'flex',justifyContent:'space-between' }}>
                  <span style={{ fontSize:11,color:C.textMuted }}>CTA</span>
                  <span style={{ fontSize:11,color:form.cta_label?C.text:C.textMuted }}>
                    {form.cta_label||'None'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'sent' && (
        <div>
          {loading ? (
            <div style={{ display:'flex',justifyContent:'center',padding:'60px' }}>
              <Loader2 style={{ width:22,height:22,color:C.blue,animation:'spin 1s linear infinite' }}/>
            </div>
          ) : broadcasts.length === 0 ? (
            <div style={{ textAlign:'center',padding:'60px',background:C.bgCard,borderRadius:12,border:`1px solid ${C.border}` }}>
              <Megaphone style={{ width:32,height:32,color:C.textMuted,margin:'0 auto 10px' }}/>
              <p style={{ color:C.textSub,fontSize:13,margin:0 }}>No broadcasts yet. Compose one!</p>
            </div>
          ) : (
            <div style={{ display:'flex',flexDirection:'column',gap:8 }}>
              {broadcasts.map(bc=>(
                <BroadcastCard key={bc.id} bc={bc} onDelete={deleteBc} />
              ))}
            </div>
          )}
        </div>
      )}
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoBroadcastPage;
